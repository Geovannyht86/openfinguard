"""AuditGuard: a self-contained HTML report.

One file, no JavaScript, no external resources. Security properties (tested in a real
browser and in ``tests/test_html_report.py``):

* every value that comes from data goes through :func:`_text` (HTML escaping);
* a Content-Security-Policy of ``default-src 'none'`` allows only this file's own style
  sheet, by hash: even if markup slipped through, nothing could run, load or be sent;
* control, bidirectional and invisible characters are shown as visible ``\\uXXXX``
  escapes, so data cannot reorder or hide what the reader sees.

Evidence is always shown in full: filters only hide findings on screen, never in print,
and each filter says how many findings it covers.
"""

from __future__ import annotations

import base64
import hashlib
import html
from collections.abc import Iterable, Mapping
from typing import Any

from openfinguard.audit import notes_of, suppression_text
from openfinguard.engine import AuditReport, RuleRun
from openfinguard.findings import Finding, Severity
from openfinguard.i18n import LABELS, localize, localize_rule

_SEVERITIES = sorted(Severity, reverse=True)

_DARK = """
--bg:#0c1524;--surface:#131f33;--raised:#1a2942;--ink:#eef1f6;--muted:#a9b5c8;--line:#2b3c59;
--accent:#8fb4ea;--pass:#5fc894;--fail:#ff8f85;--incomplete:#f0b65a;
--critical:#ff8f85;--high:#f79a62;--medium:#e3bd55;--low:#83b3ee;--info:#a9b5c8;
color-scheme:dark;
"""

_CSS = (
    """
:root{--bg:#f7f5f1;--surface:#fff;--raised:#f1efea;--ink:#14213a;--muted:#51607a;--line:#d9d6ce;
--accent:#1f4f8f;--pass:#1c6e45;--fail:#a9281f;--incomplete:#8a5200;
--critical:#a9281f;--high:#b34700;--medium:#806000;--low:#2a62a8;--info:#51607a;
color-scheme:light;
--sans:ui-sans-serif,"Inter","Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not(:has(#theme-light:checked)){"""
    + _DARK
    + """}}
:root:has(#theme-dark:checked){"""
    + _DARK
    + """}
*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--sans)}
a{color:var(--accent);text-underline-offset:.2em}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:3px}
.skip{position:absolute;left:-999px}
.skip:focus{left:1rem;top:1rem;z-index:2;background:var(--surface);padding:.6rem 1rem}
.wrap{max-width:1080px;margin:0 auto;padding:0 24px}
.top{background:#0f1c33;color:#fff}
.top .wrap{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;padding-block:18px}
.brand{display:flex;gap:12px;align-items:center;font-weight:650;letter-spacing:.01em}
.brand svg{width:30px;height:30px;flex:none}
.top .kind{color:#c3cde0}
.seg{border:0;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.seg legend{float:left;padding:0 6px 0 0;font-size:.85rem}
.seg label{position:relative;cursor:pointer;font-size:.85rem}
.seg input{position:absolute;opacity:0;inset:0;margin:0;cursor:pointer;width:100%;height:100%}
.seg span{display:block;padding:5px 11px;border:1px solid var(--line);border-radius:6px}
.seg input:checked+span{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.seg input:focus-visible+span{outline:3px solid var(--accent);outline-offset:2px}
.seg.theme{margin-left:auto}
.theme span{border-color:#4a5c7d}
.theme input:checked+span{background:#fff;color:#0f1c33;border-color:#fff}
.theme input:focus-visible+span{outline-color:#8fb4ea}
h1{font-size:1rem;margin:0;font-weight:650}
h2{font-size:1.3rem;margin:44px 0 14px;letter-spacing:-.01em}
h3{font-size:1.02rem;margin:0;font-weight:650}
.verdict{margin-top:28px;background:var(--surface);border:1px solid var(--line);border-radius:10px;
padding:24px 26px;display:grid;grid-template-columns:auto 1fr;gap:6px 20px;align-items:center}
.verdict svg{width:52px;height:52px;grid-row:span 2}
.verdict strong{font-size:2rem;line-height:1.1;letter-spacing:-.01em}
.verdict p{margin:0;color:var(--muted);max-width:68ch}
.verdict ul{grid-column:1/-1;margin:12px 0 0;padding-left:1.2rem}
.pass strong,.pass svg{color:var(--pass)}
.fail strong,.fail svg{color:var(--fail)}
.incomplete strong,.incomplete svg{color:var(--incomplete)}
.tiles{display:flex;flex-wrap:wrap;gap:1px;
margin:18px 0 0;background:var(--line);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
.tiles div{background:var(--surface);padding:14px 18px;flex:1 1 150px;display:flex;
flex-direction:column-reverse}
.tiles dt{color:var(--muted);font-size:.88rem}
.tiles dd{margin:0;font-size:1.65rem;font-weight:620;font-variant-numeric:tabular-nums}
.bar{display:block;width:100%;height:12px;margin:0 0 14px}
table{border-collapse:collapse;width:100%;font-size:.94rem}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
thead th{color:var(--muted);font-weight:600;font-size:.85rem;border-bottom-width:2px}
tbody th{font-weight:600}
tbody tr:last-child>*{border-bottom:0}
.num{text-align:right;font-variant-numeric:tabular-nums}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px 20px}
.scroll{overflow-x:auto}
.facts{display:grid;grid-template-columns:max-content 1fr;gap:8px 22px;margin:0}
.facts dt{color:var(--muted)}
.facts dd{margin:0;overflow-wrap:anywhere}
code,.mono{font-family:var(--mono);font-size:.9em}
.sev{white-space:nowrap;font-weight:600}
.sev svg{width:11px;height:11px;margin-right:7px;vertical-align:-.5px}
"""
    + "".join(f".s-{s.label}{{color:var(--{s.label})}}\n" for s in _SEVERITIES)
    + """
.rules [class^=st-]{white-space:nowrap}
.st-failed{font-weight:600}
.st-error,.st-truncated{color:var(--incomplete);font-weight:600}
.st-not_applicable{color:var(--muted)}
.desc{display:block;color:var(--muted);font-size:.9rem;max-width:72ch}
.filters{margin:0 0 16px}
.accepted{margin:12px 0 0;padding-top:12px;border-top:1px solid var(--line);font-weight:600}
.finding{background:var(--surface);border:1px solid var(--line);border-radius:10px;margin:0 0 14px;
padding:18px 20px}
.finding header{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline}
.finding h3{overflow-wrap:anywhere}
.finding .rule{color:var(--muted);font-size:.9rem}
.finding .msg{margin:10px 0 14px;max-width:78ch;overflow-wrap:anywhere}
.finding h4{margin:0 0 4px;font-size:.85rem;color:var(--muted);font-weight:600}
.finding .rec{margin:0 0 12px;max-width:78ch}
.ev{font-size:.88rem;margin-bottom:12px}
.ev th{width:1%;white-space:nowrap;font-family:var(--mono);font-weight:500;color:var(--muted)}
.ev th,.ev td{padding:5px 10px}
.ev td{font-family:var(--mono);overflow-wrap:anywhere;white-space:pre-wrap}
.ev table{font-size:1em}
.ev thead th{width:auto;font-size:1em;border-bottom-width:1px}
.fp{color:var(--muted);font-size:.85rem;margin:0}
.ctl{border:1px dotted var(--incomplete);border-radius:3px;color:var(--incomplete)}
footer{margin:48px 0 40px;color:var(--muted);font-size:.9rem;border-top:1px solid var(--line);
padding-top:18px}
/* Filters exist only on screen: a printed report always has every finding. */
@media screen{
"""
    + "".join(
        f":root:has(#show-{s.label}:checked) .finding:not(.f-{s.label}){{display:none}}\n"
        for s in _SEVERITIES
    )
    + """}
@media (max-width:640px){.wrap{padding:0 16px}.seg.theme{margin-left:0}
.verdict{padding:18px;gap:6px 14px}
.verdict strong{font-size:1.5rem}.verdict svg{width:38px;height:38px}.finding,.panel{padding:14px}
.facts{grid-template-columns:1fr;gap:2px}.facts dd{margin-bottom:10px}
.rules .mod,.rules .sevcol,.rules thead{display:none}
.rules tr{display:grid;grid-template-columns:auto 1fr auto;padding:8px 0;
border-bottom:1px solid var(--line)}
.rules tbody th,.rules tbody td{border:0;padding:3px 6px}
.rules td:nth-child(2){grid-row:2;grid-column:1/-1}th,td{padding:8px}}
@media print{:root,:root:has(#theme-dark:checked){--bg:#fff;--surface:#fff;--raised:#fff;
--ink:#111;--muted:#444;--line:#bbb;--accent:#111;--pass:#1c6e45;--fail:#a9281f;--incomplete:#8a5200;
--critical:#a9281f;--high:#b34700;--medium:#806000;--low:#2a62a8;--info:#444;color-scheme:light}
body{font-size:10.5pt}.wrap{max-width:none;padding:0}.top{background:none;color:#111}
.top .kind{color:#444}.theme,.filters,.skip{display:none}
.finding,.verdict,tr{break-inside:avoid}h2{break-after:avoid}.scroll{overflow:visible}
.bar,.sev svg,.verdict svg{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""
)

_CSP = (
    "default-src 'none'; style-src 'sha256-"
    + base64.b64encode(hashlib.sha256(_CSS.encode()).digest()).decode()
    + "'; base-uri 'none'; form-action 'none'"
)

_LOGO = (
    '<svg viewBox="0 0 32 32" fill="none" aria-hidden="true">'
    '<path d="M16 2.5 27.5 7v8.6c0 6.6-4.7 11.4-11.5 13.9C9.2 27 4.5 22.2 4.5 15.6V7z" '
    'stroke="#8fb4ea" stroke-width="2"/>'
    '<path d="M10 12.5h12M10 18.5h12" stroke="#fff" stroke-width="2.6" '
    'stroke-linecap="round"/></svg>'
)

_VERDICT_ICONS = {
    "pass": '<path d="m15 25 7 7 12-14"/>',
    "fail": '<path d="m17 17 14 14M31 17 17 31"/>',
    "incomplete": '<path d="M24 13v13M24 33v.5"/>',
}

# A different shape per severity: the level never depends on colour alone.
_SEVERITY_SHAPES = {
    Severity.CRITICAL: '<path d="M4 0h4l4 4v4l-4 4H4L0 8V4z"/>',
    Severity.HIGH: '<path d="M6 0l6 11H0z"/>',
    Severity.MEDIUM: '<path d="M6 0l6 6-6 6-6-6z"/>',
    Severity.LOW: '<rect width="12" height="12" rx="1.5"/>',
    Severity.INFO: '<circle cx="6" cy="6" r="5.5"/>',
}


def _text(value: object) -> str:
    """Escape ``value`` for HTML and make characters nobody can see visible."""
    text = str(value)
    if text.isprintable():
        return html.escape(text)
    return "".join(
        html.escape(c) if c.isprintable() or c == "\n" else _escape_sequence(c) for c in text
    )


def _escape_sequence(char: str) -> str:
    code = ord(char)
    shown = f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"
    return f'<span class="ctl">{shown}</span>'


def _severity(severity: Severity, t: Mapping[str, str]) -> str:
    return (
        f'<span class="sev s-{severity.label}"><svg viewBox="0 0 12 12" fill="currentColor" '
        f'aria-hidden="true">{_SEVERITY_SHAPES[severity]}</svg>{t[severity.label]}</span>'
    )


def _value(value: Any, t: Mapping[str, str]) -> str:
    """Evidence as text or nested tables. Nothing is summarised or left out."""
    if isinstance(value, Mapping):
        rows = "".join(
            f'<tr><th scope="row">{_text(k)}</th><td>{_value(v, t)}</td></tr>'
            for k, v in value.items()
        )
        return f"<table><tbody>{rows}</tbody></table>"
    if isinstance(value, list):
        if not value:
            return "[]"
        first = value[0]
        if isinstance(first, dict) and all(
            isinstance(v, dict) and list(v) == list(first) for v in value
        ):
            head = "".join(f'<th scope="col">{_text(k)}</th>' for k in first)
            rows = "".join(
                "<tr>" + "".join(f"<td>{_value(v, t)}</td>" for v in row.values()) + "</tr>"
                for row in value
            )
            return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
        return ", ".join(
            _value(v, t) if isinstance(v, dict | list) else _scalar(v, quote=True) for v in value
        )
    return _scalar(value)


def _scalar(value: Any, *, quote: bool = False) -> str:
    if value is None or isinstance(value, bool):
        return {None: "null", True: "true", False: "false"}[value]
    if isinstance(value, str):
        # Quotes show where a text starts and ends when that would not be visible.
        if quote or value != value.strip() or value in {"", "null", "true", "false"}:
            return f"&quot;{_text(value)}&quot;"
        return _text(value)
    return _text(value)


def _finding(finding: Finding, names: Mapping[str, str], t: Mapping[str, str], lang: str) -> str:
    data = finding.to_dict()
    message, recommendation = localize(finding, lang)
    name = names.get(finding.rule_id, "")
    evidence = (
        f'<h4>{t["evidence"]}</h4><div class="ev scroll">{_value(data["evidence"], t)}</div>'
        if data["evidence"]
        else ""
    )
    advice = (
        f'<h4>{t["recommendation"]}</h4><p class="rec">{_text(recommendation)}</p>'
        if recommendation
        else ""
    )
    return (
        f'<article class="finding f-{finding.severity.label}"><header>'
        f"{_severity(finding.severity, t)}<h3>{_text(finding.subject)}</h3>"
        f'<span class="rule"><code>{_text(finding.rule_id)}</code> {_text(name)}</span></header>'
        f'<p class="msg">{_text(message)}</p>{evidence}{advice}'
        f'<p class="fp">{t["fingerprint"]}: <code>{data["fingerprint"]}</code></p></article>'
    )


def _severity_bar(counts: Mapping[str, int], total: int) -> str:
    """One stacked bar; the table under it carries the same numbers as text."""
    x, parts, shown = 0.0, [], [s for s in _SEVERITIES if counts[s.label]]
    for severity in shown:
        # Every level present stays visible, however small its share.
        width = 1000 * (0.02 + (1 - 0.02 * len(shown)) * counts[severity.label] / total)
        parts.append(
            f'<rect class="s-{severity.label}" fill="currentColor" x="{x:.1f}" y="0" '
            f'width="{max(width - 3, 1):.1f}" height="12"/>'
        )
        x += width
    return (
        '<svg class="bar" viewBox="0 0 1000 12" preserveAspectRatio="none" aria-hidden="true">'
        + "".join(parts)
        + "</svg>"
    )


def _radios(name: str, legend: str, options: Iterable[tuple[str, str]]) -> str:
    items = "".join(
        f'<label><input type="radio" name="{name}" id="{name}-{value}"'
        f"{' checked' if index == 0 else ''}><span>{label}</span></label>"
        for index, (value, label) in enumerate(options)
    )
    return f'<fieldset class="seg {name}"><legend>{legend}</legend>{items}</fieldset>'


def _rule_row(run: RuleRun, rule: Mapping[str, str], t: Mapping[str, str]) -> str:
    status = t[run.status] + (f" ({t['truncated']})" if run.truncated else "")
    css = "truncated" if run.truncated else run.status
    severity = _severity(Severity.parse(rule["severity"]), t) if rule.get("severity") else ""
    return (
        f'<tr><th scope="row"><code>{_text(run.rule_id)}</code></th>'
        f"<td>{_text(rule.get('name', ''))}"
        f'<span class="desc">{_text(rule.get("description", ""))}</span></td>'
        f'<td class="mod">{_text(rule.get("module", ""))}</td>'
        f'<td class="sevcol">{severity}</td>'
        f'<td class="st-{css}">{status}</td><td class="num">{run.findings}</td></tr>'
    )


def render_html(report: AuditReport, fail_on: Severity = Severity.LOW, *, lang: str = "en") -> str:
    """The whole report as one offline HTML page."""
    t = LABELS[lang]
    status = report.status(fail_on)
    counts = report.counts()
    total = len(report.findings)
    rules = {r.rule_id: localize_rule(r.rule, lang) for r in report.runs if r.rule}
    names = {rule_id: rule["name"] for rule_id, rule in rules.items()}
    ran = sum(1 for r in report.runs if r.status in {"passed", "failed"})
    skipped = sum(1 for r in report.runs if r.status == "not_applicable")

    reasons = "".join(
        f"<li>{t[f'reason_{reason}']}</li>" for reason in report.incomplete_reasons_at(fail_on)
    )
    tiles = [
        (t["findings"], total),
        (t["records"], report.record_count),
        (t["unreadable_records"], report.unreadable_records),
        (t["rules_run"], ran),
        (t["not_applicable"], skipped),
    ]
    facts = [
        (t["source"], _text(report.dataset_source)),
        ("SHA-256", f"<code>{_text(report.dataset_fingerprint)}</code>"),
        (t["generated_at"], _text(report.generated_at)),
        (t["tool_version"], f"OpenFinGuard {_text(report.tool_version)}"),
        (t["fail_on"], f"{t[fail_on.label]} {t['and_above']}"),
    ]
    facts += [(k, f"<code>{_text(v)}</code>") for k, v in notes_of(report, t)]

    out = [
        f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{_CSP}">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="referrer" content="no-referrer">\n'
        f"<title>{t[f'status_{status}']} - {t['report_title']} - "
        f"{_text(report.dataset_source)}</title>\n<style>{_CSS}</style>\n</head>\n<body>\n",
        f'<a class="skip" href="#findings">{t["skip"]}</a>\n'
        f'<div class="top"><div class="wrap"><div class="brand">{_LOGO}OpenFinGuard</div>'
        f'<h1 class="kind">{t["report_title"]}</h1>',
        _radios(
            "theme",
            t["theme"],
            [("auto", t["auto"]), ("light", t["light"]), ("dark", t["dark"])],
        ),
        "</div></div>\n",
        f'<main class="wrap">\n<section class="verdict {status}">'
        '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'<circle cx="24" cy="24" r="21"/>{_VERDICT_ICONS[status]}</svg>'
        f"<strong>{t[f'status_{status}']}</strong><p>{t[f'verdict_{status}']}</p>"
        + (f"<ul>{reasons}</ul>" if reasons else "")
        + "</section>\n",
        '<dl class="tiles">'
        + "".join(f"<div><dt>{k}</dt><dd>{v:,}</dd></div>" for k, v in tiles)
        + "</dl>\n",
    ]
    if report.errors:
        out.append(
            f'<h2>{t["errors"]}</h2>\n<div class="panel scroll"><table><tbody>'
            + "".join(
                f'<tr><th scope="row"><code>{_text(e.rule_id)}</code></th>'
                f'<td class="mono">{_text(e.error)}</td></tr>'
                for e in report.errors
            )
            + "</tbody></table></div>\n"
        )
    out.append(f'<h2>{t["summary"]}</h2>\n<div class="panel">')
    if total:
        out.append(_severity_bar(counts, total))
    out.append(
        f'<table><thead><tr><th scope="col">{t["severity"]}</th>'
        f'<th scope="col" class="num">{t["findings"]}</th></tr></thead><tbody>'
        + "".join(
            f'<tr><th scope="row">{_severity(s, t)}</th><td class="num">{counts[s.label]}</td></tr>'
            for s in _SEVERITIES
        )
        + "</tbody></table></div>\n"
    )
    out.append(
        f'<h2>{t["dataset"]}</h2>\n<dl class="panel facts">'
        + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)
        + "</dl>\n"
    )
    out.append(f'<h2 id="findings" tabindex="-1">{t["findings"]} ({total})</h2>\n')
    if total:
        present = [s for s in _SEVERITIES if counts[s.label]]
        if len(present) > 1:
            out.append(
                _radios(
                    "show",
                    t["show"],
                    [("all", f"{t['all']} ({total})")]
                    + [(s.label, f"{t[s.label]} ({counts[s.label]})") for s in present],
                ).replace('class="seg show"', 'class="seg filters"')
            )
        out.extend(_finding(f, names, t, lang) + "\n" for f in report.findings)
    else:
        out.append(f"<p>{t['no_findings']}</p>\n")
    if report.suppressed:
        out.append(
            f"<h2>{t['suppressed']} ({len(report.suppressed)})</h2>\n"
            f"<p>{t['suppressed_help']}</p>\n"
        )
        for s in report.suppressed:
            card = _finding(s.finding, names, t, lang)
            why = f'<p class="accepted">{_text(suppression_text(s.suppression, t))}</p>'
            out.append(card.replace("</article>", why + "</article>") + "\n")
    out.append(
        f"<h2>{t['rules']} ({len(report.runs)})</h2>\n"
        + (f"<p>{t['not_applicable']}: {t['na_help']}</p>\n" if skipped else "")
        + '<div class="panel scroll"><table class="rules"><thead><tr>'
        f'<th scope="col">{t["rule"]}</th><th scope="col">{t["name"]}</th>'
        f'<th scope="col" class="mod">{t["module"]}</th>'
        f'<th scope="col" class="sevcol">{t["severity"]}</th>'
        f'<th scope="col">{t["status"]}</th><th scope="col" class="num">{t["findings"]}</th>'
        "</tr></thead><tbody>"
        + "".join(_rule_row(r, rules.get(r.rule_id, {}), t) for r in report.runs)
        + "</tbody></table></div>\n"
    )
    disclaimer = t["disclaimer"] if lang != "en" else report.disclaimer
    out.append(f"<footer>{_text(disclaimer)}</footer>\n</main>\n</body>\n</html>\n")
    return "".join(out)
