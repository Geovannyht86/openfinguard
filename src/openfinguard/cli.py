"""Command line interface.

Exit codes (stable, for CI/CD):

====  ===========================================================================
0     audit complete, no finding at or above ``--fail-on``
1     audit complete, findings at or above ``--fail-on``
2     usage error or unreadable input / configuration
3     audit incomplete: a rule crashed or hit its finding limit, nothing could be
      checked, records were unreadable (and nothing else failed), or the DB failed
====  ===========================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from collections.abc import Callable, Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from openfinguard import __version__
from openfinguard.audit import render_json, render_markdown, render_terminal
from openfinguard.config import AuditConfig, load_config_file
from openfinguard.engine import AuditReport, Engine, Limits, Rule
from openfinguard.findings import Severity
from openfinguard.html_report import render_html
from openfinguard.i18n import LABELS, LANGUAGES, localize_rule
from openfinguard.invariants import FunctionInvariant, load_invariant_file
from openfinguard.loader import InputError, load_dataset_file, parse_dataset
from openfinguard.model import Dataset
from openfinguard.registry import default_rules, select_rules
from openfinguard.sarif import render_sarif
from openfinguard.security import safe_error_message

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_INCOMPLETE = 3


_EXAMPLES = """\
examples:
  openfinguard demo                                          see what a report looks like
  openfinguard validate books.json                           check the input first
  openfinguard audit -i books.json                           audit a JSON dataset
  openfinguard audit -i books.json --format html -o report.html
  openfinguard rules --lang es                               list the rules in Spanish

Documentation: https://github.com/Geovannyht86/openfinguard
"""

_AUDIT_EXAMPLES = """\
examples:
  openfinguard audit -i books.json --rules LG,TG --fail-on high
  openfinguard audit -i books.json --format html --lang es -o informe.html
  openfinguard audit --postgres mapping.toml --format json -o report.json
  openfinguard audit -i exports/ --config openfinguard.toml  # a directory of CSV files
  openfinguard audit -i books.json --invariants my_rules.py

exit codes: 0 pass, 1 findings, 2 usage or input error, 3 incomplete (never a pass)
"""


class _UsageError(Exception):
    pass


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openfinguard",
        description=(
            "Verify the financial, accounting and transactional integrity of data. "
            "Exit codes: 0 pass, 1 findings, 2 usage/input error, "
            "3 audit incomplete (never treat it as a pass)."
        ),
    )
    # Shown exactly as written: argparse would join the example lines.
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.description = textwrap.fill(parser.description or "", 88)
    parser.epilog = _EXAMPLES
    parser.add_argument("--version", action="version", version=f"openfinguard {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def language_option(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--lang",
            choices=LANGUAGES,
            default="en",
            help="language of the report (default: en); rule ids, evidence and fingerprints "
            "do not change",
        )

    def output_options(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--format",
            choices=["terminal", "json", "markdown", "html", "sarif"],
            default="terminal",
            help="report format (default: terminal); html is one self-contained offline page, "
            "sarif is for code-scanning tools",
        )
        p.add_argument("--output", "-o", type=Path, help="write the report to this file")
        p.add_argument(
            "--fail-on",
            default="low",
            metavar="SEVERITY",
            help="lowest severity that makes the command fail (default: low; info never fails)",
        )
        p.add_argument(
            "--no-color",
            action="store_true",
            help="disable ANSI colors (also: NO_COLOR, or output that is not a terminal)",
        )
        language_option(p)

    def rule_options(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--rules", default="", help="only run these rule ids or prefixes, e.g. LG,TG002"
        )
        p.add_argument("--exclude", default="", help="skip these rule ids or prefixes")
        p.add_argument(
            "--invariants",
            type=Path,
            action="append",
            default=[],
            metavar="FILE.py",
            help="load custom invariants from a Python file (executes the file; trusted code only)",
        )
        p.add_argument(
            "--config",
            type=Path,
            metavar="FILE.toml",
            help="states, idempotency scope and accepted findings (suppressions with expiry)",
        )
        p.add_argument(
            "--as-of",
            metavar="ISO8601",
            help="reference time for staleness checks (e.g. 2026-01-31T00:00:00+00:00)",
        )
        p.add_argument(
            "--max-findings-per-rule",
            type=int,
            default=1000,
            help="findings kept per rule; reaching it makes the audit incomplete (exit 3)",
        )
        p.add_argument("--max-records", type=int, default=5_000_000)

    audit = sub.add_parser(
        "audit",
        help="audit a dataset file or a PostgreSQL database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_AUDIT_EXAMPLES,
    )
    source = audit.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--input", "-i", type=Path, help="JSON dataset file, or a directory of CSV files"
    )
    source.add_argument(
        "--postgres",
        type=Path,
        metavar="MAPPING.toml",
        help="read from PostgreSQL using this mapping (DSN comes from an environment variable)",
    )
    rule_options(audit)
    output_options(audit)

    validate = sub.add_parser("validate", help="check that a dataset file is well formed")
    validate.add_argument("input", type=Path, help="JSON dataset file, or a directory of CSV files")
    validate.add_argument("--format", choices=["terminal", "json"], default="terminal")

    rules = sub.add_parser("rules", help="list the available rules")
    rules.add_argument("--format", choices=["terminal", "json", "markdown"], default="terminal")
    language_option(rules)

    demo = sub.add_parser(
        "demo", help="audit built-in synthetic data with planted defects and self-check the result"
    )
    demo.add_argument(
        "--dataset",
        choices=["defective", "clean"],
        default="defective",
        help="which synthetic dataset to report on (default: defective)",
    )
    demo.add_argument("--write-dataset", type=Path, help="also save the synthetic dataset as JSON")
    output_options(demo)
    return parser


def _write(text: str, output: Path | None, stream: TextIO) -> None:
    # Data may hold characters the target cannot encode (a lone surrogate, or anything
    # outside a non-UTF-8 console). Show them as \\uXXXX instead of losing the report;
    # in JSON that is the same string.
    if output is not None:
        output.write_bytes(text.encode("utf-8", "backslashreplace"))
        return
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
    except UnicodeEncodeError:
        if text.startswith("{"):  # JSON has no \\UXXXXXXXX escape, so let json do it
            text = json.dumps(json.loads(text), indent=2) + "\n"
        text = text.encode(encoding, "backslashreplace").decode(encoding)
    stream.write(text)


def _check_output(output: Path | None, inputs: Iterable[Path | None]) -> None:
    """Fail before the audit, not after it, and never overwrite what is being audited."""
    if output is None:
        return
    if output.is_dir() or not output.parent.is_dir():
        raise _UsageError(f"cannot write {output}: not a file in an existing directory")
    for path in inputs:
        if path is not None and path.is_dir() and output.parent.samefile(path):
            raise _UsageError(f"--output cannot be inside the input directory {path}")
        if path is not None and path.exists() and output.exists() and output.samefile(path):
            raise _UsageError(f"--output would overwrite the input file {path}")


def _render(report: AuditReport, args: argparse.Namespace, stream: TextIO) -> None:
    fail_on = Severity.parse(args.fail_on)
    if args.format == "json":
        text = render_json(report, fail_on, lang=args.lang)
    elif args.format == "markdown":
        text = render_markdown(report, fail_on, lang=args.lang)
    elif args.format == "html":
        text = render_html(report, fail_on, lang=args.lang)
    elif args.format == "sarif":
        audited = getattr(args, "input", None) or getattr(args, "postgres", None)
        text = render_sarif(
            report, fail_on, lang=args.lang, artifact=audited.as_posix() if audited else None
        )
    else:
        color = (
            args.output is None
            and not args.no_color
            and "NO_COLOR" not in os.environ
            and stream.isatty()
        )
        text = render_terminal(report, fail_on, color=color, lang=args.lang)
    _write(text, args.output, stream)


_EXIT_CODES = {"pass": EXIT_OK, "fail": EXIT_FINDINGS, "incomplete": EXIT_INCOMPLETE}


def _exit_code(report: AuditReport, fail_on: Severity) -> int:
    return _EXIT_CODES[report.status(fail_on)]


def _parse_as_of(text: str | None) -> datetime | None:
    if text is None:
        return None
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise _UsageError(f"--as-of must be an ISO 8601 timestamp, got {text!r}") from None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _split(text: str) -> list[str]:
    return [part for part in text.split(",") if part.strip()]


def _build_rules(args: argparse.Namespace, config: AuditConfig) -> list[Rule]:
    rules = config.rules(as_of=_parse_as_of(args.as_of))
    for file in args.invariants:
        rules.extend(load_invariant_file(file))
    return select_rules(rules, only=_split(args.rules), exclude=_split(args.exclude))


def _limits(args: argparse.Namespace) -> Limits:
    try:
        return Limits(
            max_findings_per_rule=args.max_findings_per_rule, max_records=args.max_records
        )
    except ValueError as exc:
        raise _UsageError(str(exc)) from None


def _load(args: argparse.Namespace, limits: Limits) -> Dataset:
    if args.input is not None:
        return load_dataset_file(args.input, limits=limits)
    from openfinguard.adapters.postgres import (  # noqa: PLC0415
        load_from_postgres,
        load_mapping_file,
    )

    return load_from_postgres(load_mapping_file(args.postgres), limits=limits)


def _progress(err: TextIO) -> Callable[[int, int, str], None] | None:
    """Progress on stderr, only for a person watching a terminal."""
    if not err.isatty():
        return None

    def show(position: int, total: int, rule_id: str) -> None:
        # Erase the line at the last rule so the report starts clean.
        end = "\r\033[K" if position == total else ""
        err.write(f"\r\033[Kchecking {position}/{total} {rule_id}{end}")
        err.flush()

    return show


def cmd_audit(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    fail_on = Severity.parse(args.fail_on)
    limits = _limits(args)
    _check_output(args.output, [args.input, args.postgres, args.config, *args.invariants])
    config = load_config_file(args.config) if args.config else AuditConfig()
    rules = _build_rules(args, config)
    try:
        dataset = _load(args, limits)
    except InputError as exc:
        raise _UsageError(str(exc)) from None
    report = config.apply(Engine(rules, limits).run(dataset, progress=_progress(err)))
    _render(report, args, out)
    return _exit_code(report, fail_on)


def _built_in_tables() -> set[str]:
    rules = [r for r in default_rules() if isinstance(r, FunctionInvariant)]
    return {name for r in rules for name in (*r.requires, *r.requires_any)}


def cmd_validate(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    try:
        dataset = load_dataset_file(args.input)
    except InputError as exc:
        raise _UsageError(str(exc)) from None
    counts = {
        "accounts": len(dataset.accounts),
        "entries": len(dataset.entries),
        "postings": len(dataset.postings),
        "transactions": len(dataset.transactions),
        "tables": {name: len(rows) for name, rows in sorted(dataset.tables.items())},
    }
    unused = sorted(set(dataset.tables) - _built_in_tables())
    issues = [
        {
            "collection": i.collection,
            "index": i.index,
            "record_id": i.record_id,
            "field": i.field,
            "problem": i.problem,
        }
        for i in dataset.issues
    ]
    if args.format == "json":
        payload = {
            "valid": not issues,
            "records": counts,
            "issues": issues,
            "ignored_fields": list(dataset.ignored_fields),
            "tables_without_built_in_rules": unused,
        }
        out.write(json.dumps(payload, indent=2) + "\n")
    else:
        out.write(f"{args.input.name}: {dataset.record_count} records loaded\n")
        for name, value in counts.items():
            out.write(f"  {name}: {value}\n")
        for i in issues:
            label = i["record_id"] if i["record_id"] is not None else f"#{i['index']}"
            out.write(f"  INVALID {i['collection']} {label}: field '{i['field']}' {i['problem']}\n")
        for field in dataset.ignored_fields:
            out.write(f"  note: field {field!r} is not used by any check; is the name right?\n")
        for name in unused:
            out.write(
                f"  note: no built-in rule reads table {name!r}; only custom invariants can\n"
            )
        out.write("Valid.\n" if not issues else f"{len(issues)} invalid record(s).\n")
    return EXIT_OK if not issues else EXIT_FINDINGS


def cmd_rules(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    rules = [localize_rule(r.describe(), args.lang) for r in default_rules()]
    if args.format == "json":
        out.write(json.dumps(rules, indent=2) + "\n")
    elif args.format == "markdown":
        t = LABELS[args.lang]
        checks = "Checks" if args.lang == "en" else "Qué revisa"
        out.write(
            f"| {t['rule']} | {t['module']} | {t['severity']} | {t['name']} | {checks} |\n"
            "|---|---|---|---|---|\n"
        )
        for r in rules:
            out.write(
                f"| {r['id']} | {r['module']} | {r['severity']} | {r['name']} | "
                f"{r['description']} |\n"
            )
    else:
        for r in rules:
            out.write(f"{r['id']:6} {r['module']:17} {r['severity']:9} {r['name']}\n")
            out.write(f"       {r['description']}\n")
    return EXIT_OK


def cmd_demo(args: argparse.Namespace, out: TextIO, err: TextIO) -> int:
    from openfinguard import demo  # noqa: PLC0415

    _check_output(args.write_dataset, [])
    _check_output(args.output, [])
    if args.output is not None and args.output == args.write_dataset:
        raise _UsageError("--output and --write-dataset must be different files")
    rules = default_rules(as_of=demo.DEMO_AS_OF)
    engine = Engine(rules)
    clean_doc, defective_doc = demo.clean_document(), demo.defective_document()
    clean = engine.run(parse_dataset(clean_doc, source="demo:clean"))
    defective = engine.run(parse_dataset(defective_doc, source="demo:defective"))

    chosen_doc, chosen = (
        (clean_doc, clean) if args.dataset == "clean" else (defective_doc, defective)
    )
    if args.write_dataset is not None:
        args.write_dataset.write_text(json.dumps(chosen_doc, indent=2) + "\n", encoding="utf-8")
    _render(chosen, args, out)

    found = {(f.rule_id, f.subject) for f in defective.findings}
    expected = set(demo.EXPECTED_FINDINGS)
    missed = sorted(expected - found)
    unexpected = sorted(found - expected)
    ok = (
        clean.complete
        and defective.complete
        and not clean.findings
        and not missed
        and not unexpected
    )
    err.write(
        f"Demo self-check: {len(expected) - len(missed)}/{len(expected)} planted defects "
        f"detected, {len(unexpected)} unexpected finding(s), clean dataset: "
        f"{len(clean.findings)} finding(s). {'PASSED' if ok else 'FAILED'}\n"
    )
    for rule_id, subject in missed:
        err.write(f"  missed: {rule_id} {subject}\n")
    for rule_id, subject in unexpected:
        err.write(f"  unexpected: {rule_id} {subject}\n")
    # The demo verifies the tool itself: a passing self-check exits 0 even though the
    # defective books have findings. A failed self-check means OpenFinGuard is broken.
    return EXIT_OK if ok else EXIT_INCOMPLETE


_COMMANDS = {"audit": cmd_audit, "validate": cmd_validate, "rules": cmd_rules, "demo": cmd_demo}


def main(
    argv: Sequence[str] | None = None, *, out: TextIO | None = None, err: TextIO | None = None
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits on --help, --version and usage errors
        return int(exc.code) if isinstance(exc.code, int) else EXIT_USAGE
    if args.command is None:
        parser.print_help(out)
        return EXIT_USAGE
    try:
        if hasattr(args, "fail_on"):
            Severity.parse(args.fail_on)
        return _COMMANDS[args.command](args, out, err)
    except (_UsageError, ValueError) as exc:
        err.write(f"openfinguard: error: {safe_error_message(exc).split(': ', 1)[-1]}\n")
        return EXIT_USAGE
    except Exception as exc:
        from openfinguard.adapters.postgres import AdapterError  # noqa: PLC0415

        if isinstance(exc, AdapterError):
            err.write(f"openfinguard: database error: {exc}\n")
        else:
            err.write(f"openfinguard: internal error: {safe_error_message(exc)}\n")
        return EXIT_INCOMPLETE


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
