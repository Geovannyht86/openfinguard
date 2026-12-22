"""Golden-file test: messages and evidence of every demo finding are a contract.

Evidence must let a reviewer reproduce each finding, so any change to it has to
be deliberate: regenerate with ``python scripts/update_golden.py`` and review
the diff.
"""

import json
from pathlib import Path

from openfinguard import Engine, default_rules, parse_dataset
from openfinguard.demo import DEMO_AS_OF, defective_document

GOLDEN = Path(__file__).resolve().parent / "golden" / "demo_findings.json"


def test_demo_findings_match_golden_file():
    report = Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(defective_document()))
    actual = [f.to_dict() for f in report.findings]
    expected = json.loads(GOLDEN.read_text())
    assert len(actual) == len(expected)
    for got, want in zip(actual, expected, strict=True):
        assert got == want, f"{want['rule_id']} {want['subject']} changed"
