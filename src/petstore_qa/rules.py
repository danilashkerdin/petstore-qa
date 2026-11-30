"""Collection-time rules (pure functions, no pytest hooks — easy to reason about and to test).

* every test has ``@case(...)`` with a known requirement and known risks;
* exactly one pyramid-level marker unless ``nightly_only``;
* ``@known_bug("DEF-…")`` references an open defect card and becomes ``xfail(strict=True)``;
* raw ``xfail`` is not allowed — known defects are always filed.
"""

from __future__ import annotations

from collections.abc import Iterable

import pytest

from petstore_qa import case_meta, defects, traceability


def metadata_problems(
    item: pytest.Item, known_reqs: Iterable[str], known_risks: Iterable[str]
) -> list[str]:
    """All rule violations of one collected item (empty when the item is well-formed)."""
    node = item.nodeid
    meta = case_meta.case_of(item)
    if meta is None:
        return [f"{node}: missing @case(id=…, title=…, priority=…, requirement=…, risks=…)"]
    problems: list[str] = []
    if meta.requirement is None:
        problems.append(
            f"{node}: no requirement — set it in @case(...) or in the module-level CASE dict"
        )
    elif meta.requirement not in known_reqs:
        problems.append(
            f"{node}: unknown requirement {meta.requirement!r} (see petstore_qa.traceability)"
        )
    for risk in meta.risks or ():
        if risk not in known_risks:
            problems.append(f"{node}: unknown risk {risk!r} (not in docs/03-risk-assessment.md)")
    problems.extend(_level_problems(item))
    problems.extend(_xfail_problems(item))
    problems.extend(_known_bug_problems(item))
    return problems


def _level_problems(item: pytest.Item) -> list[str]:
    marks = {m.name for m in item.iter_markers()}
    if "nightly_only" in marks:
        return []
    levels = [lv for lv in case_meta.LEVELS if lv in marks]
    if len(levels) == 1:
        return []
    got = levels or "none"
    return [f"{item.nodeid}: exactly one of {case_meta.LEVELS} markers is required, got {got}"]


def _xfail_problems(item: pytest.Item) -> list[str]:
    return [
        f"{item.nodeid}: raw xfail is not allowed, use @known_bug('DEF-…') ({mark.kwargs})"
        for mark in item.iter_markers("xfail")
    ]


def _known_bug_problems(item: pytest.Item) -> list[str]:
    problems: list[str] = []
    for mark in item.iter_markers("known_bug"):
        defect_id = str(mark.args[0]) if mark.args else "?"
        card = defects.defect(defect_id)
        if card is None:
            problems.append(
                f"{item.nodeid}: known_bug('{defect_id}') - no such card in docs/defects/"
            )
        elif not card.is_open:
            problems.append(
                f"{item.nodeid}: known_bug('{defect_id}') refers to a card "
                f"with status '{card.status}'"
            )
        else:
            item.add_marker(pytest.mark.xfail(reason=f"{defect_id}: {card.title}", strict=True))
    return problems


def collection_problems(items: list[pytest.Item]) -> list[str]:
    """Rule violations of a whole collection."""
    known_reqs = traceability.requirements()
    known_risks = set(traceability.risk_ids())
    return [p for item in items for p in metadata_problems(item, known_reqs, known_risks)]
