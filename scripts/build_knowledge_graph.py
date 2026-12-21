"""Build the domain knowledge graph and merge it with Graphify's code graph.

    graphify update .                          # code + docs graph (no LLM)
    python scripts/build_knowledge_graph.py    # domain graph + merge

Graphify extracts modules, classes, functions, imports, calls and tests from the
source. This script adds what the AST cannot see, as nodes in the same
node-link format:

* ``rule:<ID>``       every built-in rule/invariant, linked to the class or
                      function implementing it and to the test files naming it;
* ``mutation:<mod>``  mutation-testing results per module (from the summary JSON);
* ``decision:D-xxx``  architecture decisions (docs/knowledge/DECISIONS.md);
* ``risk:R-xx`` / ``pending:P-xx`` (docs/knowledge/PENDING.md);
* ``finding:<rule>:<subject>`` the demo's planted defects, linked to their rule.

Output: graphify-out/domain-graph.json and graphify-out/merged-graph.json.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "graphify-out"
sys.path.insert(0, str(ROOT / "src"))

from openfinguard.demo import EXPECTED_FINDINGS  # noqa: E402
from openfinguard.invariants import FunctionInvariant  # noqa: E402
from openfinguard.registry import default_rules  # noqa: E402

# Which code each decision or risk is about (graph ids as produced by Graphify).
DECISION_LINKS = {
    "D-001": ["src_openfinguard_init"],
    "D-002": ["src_openfinguard_money"],
    "D-003": ["src_openfinguard_money", "src_openfinguard_ledger_monetaryprecisionrule"],
    "D-004": ["src_openfinguard_model_posting", "src_openfinguard_ledger_postingsiderule"],
    "D-005": ["src_openfinguard_loader", "src_openfinguard_quality_dataqualityrule"],
    "D-006": ["src_openfinguard_engine"],
    "D-007": ["src_openfinguard_adapters_postgres"],
    "D-008": ["src_openfinguard_adapters_postgres"],
    "D-009": ["src_openfinguard_invariants"],
    "D-010": ["src_openfinguard_demo"],
    "D-011": ["tests_test_golden"],
    "D-012": ["scripts_mutation_gate"],
    "D-013": [],
    "D-014": [],
    "D-015": ["src_openfinguard_transaction_idempotencyrule"],
}
RISK_LINKS = {
    "R-01": ["src_openfinguard_audit"],
    "R-02": ["src_openfinguard_library"],
    "R-03": ["src_openfinguard_invariants"],
    "R-04": ["src_openfinguard_engine", "src_openfinguard_adapters_postgres"],
    "R-05": ["src_openfinguard_loader"],
    "R-06": ["src_openfinguard_adapters_postgres"],
    "R-07": ["src_openfinguard_money"],
}


def code_id(obj: object) -> str:
    """Graphify id of the class or function implementing a rule."""
    if isinstance(obj, FunctionInvariant):
        module, name = obj.func.__module__, obj.func.__name__
    else:
        module, name = type(obj).__module__, type(obj).__name__
    return (f"src_{module}_{name}").replace(".", "_").lower()


def main() -> int:
    code_graph = json.loads((OUT / "graph.json").read_text())
    known = {n["id"] for n in code_graph["nodes"]}
    nodes: list[dict] = []
    links: list[dict] = []

    def node(node_id: str, label: str, kind: str, **meta: object) -> None:
        nodes.append(
            {
                "id": node_id,
                "label": label,
                "file_type": "knowledge",
                "_origin": "openfinguard",
                "metadata": {"kind": kind, **meta},
            }
        )

    def link(source: str, target: str, relation: str) -> None:
        if target in known or target in {n["id"] for n in nodes}:
            links.append(
                {
                    "source": source,
                    "target": target,
                    "relation": relation,
                    "confidence": "EXTRACTED",
                    "confidence_score": 1.0,
                    "weight": 1.0,
                    "_origin": "openfinguard",
                }
            )

    tests = {p: p.read_text() for p in (ROOT / "tests").glob("test_*.py")}
    for rule in default_rules():
        rid = f"rule:{rule.id}"
        node(
            rid,
            f"{rule.id} {rule.name}",
            "rule",
            module=rule.module,
            severity=rule.severity.label,
            description=rule.description,
        )
        link(rid, code_id(rule), "implemented_by")
        impl = (
            type(rule).__name__ if not isinstance(rule, FunctionInvariant) else rule.func.__name__
        )
        for path, text in sorted(tests.items()):
            if rule.id in text or re.search(rf"\b{re.escape(impl)}\b", text):
                link(rid, f"tests_{path.stem}", "tested_by")

    for (rule_id, subject), why in sorted(EXPECTED_FINDINGS.items()):
        fid = f"finding:{rule_id}:{subject}"
        node(fid, f"demo defect {subject}", "demo_finding", description=why)
        link(fid, f"rule:{rule_id}", "detected_by")

    summary_path = ROOT / "docs" / "reports" / "mutation-summary.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text())
        for module, counts in summary.get("by_module", {}).items():
            mid = f"mutation:{module}"
            total = sum(counts.values())
            node(mid, f"mutation {module}", "mutation", total=total, **counts)
            link(
                mid,
                module.replace(".", "_").replace("openfinguard", "src_openfinguard", 1),
                "mutation_tests",
            )

    decisions = (ROOT / "docs/knowledge/DECISIONS.md").read_text()
    for did, title in re.findall(r"^## (D-\d+) (.+)$", decisions, re.MULTILINE):
        node(f"decision:{did}", f"{did} {title}", "decision")
        for target in DECISION_LINKS.get(did, []):
            link(f"decision:{did}", target, "decides")

    pending = (ROOT / "docs/knowledge/PENDING.md").read_text()
    for pid, item in re.findall(r"^\| (P-\d+) \| ([^|]+) \|", pending, re.MULTILINE):
        node(f"pending:{pid}", f"{pid} {item.strip()}", "pending")
    for rid, item, kind in re.findall(
        r"^\| (R-\d+) \| ([^|]+) \| ([^|]+) \|", pending, re.MULTILINE
    ):
        node(f"risk:{rid}", f"{rid} {item.strip()}", "risk", evidence=kind.strip())
        for target in RISK_LINKS.get(rid, []):
            link(f"risk:{rid}", target, "affects")

    domain = {
        "directed": True,
        "multigraph": False,
        "graph": {"name": "openfinguard-domain"},
        "nodes": nodes,
        "links": links,
        "hyperedges": [],
    }
    (OUT / "domain-graph.json").write_text(json.dumps(domain, indent=1) + "\n")
    kinds: dict[str, int] = {}
    for n in nodes:
        kinds[n["metadata"]["kind"]] = kinds.get(n["metadata"]["kind"], 0) + 1
    print(f"domain graph: {len(nodes)} nodes {kinds}, {len(links)} links")
    # Same id space as graph.json, so domain links attach to the real code nodes
    # (`graphify merge-graphs` namespaces each input and would not connect them).
    merged = dict(code_graph)
    merged["nodes"] = code_graph["nodes"] + nodes
    merged["links"] = code_graph["links"] + links
    (OUT / "merged-graph.json").write_text(json.dumps(merged) + "\n")
    print(f"merged graph: {len(merged['nodes'])} nodes, {len(merged['links'])} links")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
