"""Cycle detection for records that reference another record (reversals, parents)."""

from __future__ import annotations

from collections.abc import Mapping


def find_cycles(references: Mapping[str, str]) -> list[list[str]]:
    """Cycles of two or more ids in ``id -> referenced id``, each starting at its smallest id.

    Linear in the number of references; the result does not depend on input order.
    """
    cycles = []
    visited: set[str] = set()
    for start in references:
        path: dict[str, None] = {}
        node: str | None = start
        while node is not None and node not in visited:
            visited.add(node)
            path[node] = None
            node = references.get(node)
        if node in path:
            steps = list(path)
            cycle = steps[steps.index(node) :]
            if len(cycle) > 1:
                first = cycle.index(min(cycle))
                cycles.append(cycle[first:] + cycle[:first])
    return sorted(cycles)
