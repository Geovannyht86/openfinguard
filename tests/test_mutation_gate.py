"""The mutation gate must fail on empty or incomplete mutation runs."""

import importlib.util
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "scripts" / "mutation_gate.py"
spec = importlib.util.spec_from_file_location("mutation_gate", GATE)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_parse_results():
    text = """
        openfinguard.ledger.x_a__mutmut_1: killed
        openfinguard.ledger.xǁRǁcheck__mutmut_2: survived
        noise line
    """
    assert gate.parse_results(text.splitlines()) == {
        "openfinguard.ledger.x_a__mutmut_1": "killed",
        "openfinguard.ledger.xǁRǁcheck__mutmut_2": "survived",
    }


def test_empty_run_fails():
    ok, summary = gate.evaluate({}, 0.9)
    assert not ok
    assert "no mutants" in summary["problems"][0]


def test_unfinished_mutants_fail_even_with_high_score():
    results = {f"m{i}": "killed" for i in range(999)} | {"m999": "not checked"}
    ok, summary = gate.evaluate(results, 0.5)
    assert not ok
    assert summary["incomplete"] == ["m999: not checked"]


def test_timeouts_and_suspicious_are_incomplete():
    for status in ("timeout", "suspicious", "segfault", "no tests"):
        ok, _ = gate.evaluate({"a": "killed", "b": status}, 0.0)
        assert not ok, status


def test_score_threshold():
    results = {"a": "killed", "b": "killed", "c": "killed", "d": "survived"}
    assert gate.evaluate(results, 0.75)[0]
    ok, summary = gate.evaluate(results, 0.8)
    assert not ok
    assert summary["survivors"] == ["d"]
