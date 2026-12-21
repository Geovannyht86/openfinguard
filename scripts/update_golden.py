"""Regenerate tests/golden/*.json after an *intended* change to findings.

    python scripts/update_golden.py

Review the diff before committing: golden files are the contract for messages
and evidence, and the mutation tests rely on them.
"""

import json
from pathlib import Path

from openfinguard import Engine, default_rules, parse_dataset
from openfinguard.demo import DEMO_AS_OF, defective_document

GOLDEN = Path(__file__).resolve().parent.parent / "tests" / "golden"


def demo_findings() -> list[dict]:
    report = Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(defective_document()))
    return [f.to_dict() for f in report.findings]


if __name__ == "__main__":
    GOLDEN.mkdir(parents=True, exist_ok=True)
    target = GOLDEN / "demo_findings.json"
    target.write_text(json.dumps(demo_findings(), indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {target}")
