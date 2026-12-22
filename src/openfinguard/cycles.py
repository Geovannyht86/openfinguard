"""Cycle detection for records that reference another record (reversals, parents)."""

from __future__ import annotations

from collections.abc import Mapping


def find_cycles(references: Mapping[str, str]) -> list[list[str]]:
    """Cycles of two or more ids in ``id -> referenced id``, each starting at its smallest id.

    Linear in the number of references; the result does not depend on input order.
    """
    cycles = []
    seen: dict[str | None, str | None] = {None: None}  # node -> start of the walk that found it
    for start in references:
        path: list[str | None] = []
        node: str | None = start
        while node not in seen:
            seen[node] = start
            path.append(node)
            node = references.get(node)  # type: ignore[arg-type]
        if seen[node] == start:
            cycle = [str(step) for step in path[path.index(node) :]]
            if len(cycle) > 1:
                first = cycle.index(min(cycle))
                cycles.append(cycle[first:] + cycle[:first])
    return sorted(cycles)
