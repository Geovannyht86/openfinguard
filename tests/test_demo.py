from openfinguard import Engine, default_rules, parse_dataset
from openfinguard.demo import DEMO_AS_OF, EXPECTED_FINDINGS, clean_document, defective_document


def audit(document):
    return Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(document))


def test_clean_demo_has_no_findings_and_every_rule_runs():
    report = audit(clean_document())
    assert report.complete
    assert report.findings == ()
    assert {r.status for r in report.runs} == {"passed"}


def test_each_planted_defect_is_detected_and_nothing_else():
    report = audit(defective_document())
    found = {(f.rule_id, f.subject) for f in report.findings}
    assert found == set(EXPECTED_FINDINGS)


def test_every_built_in_rule_is_exercised_by_the_demo():
    rule_ids = {r.id for r in default_rules()}
    assert {rule for rule, _ in EXPECTED_FINDINGS} == rule_ids


def test_demo_documents_are_deterministic():
    assert clean_document() == clean_document()
    assert defective_document() == defective_document()


def test_report_fingerprints_are_reproducible():
    a, b = audit(defective_document()), audit(defective_document())
    assert a.dataset_fingerprint == b.dataset_fingerprint
    assert [f.fingerprint for f in a.findings] == [f.fingerprint for f in b.findings]
