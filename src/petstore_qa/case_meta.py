"""Test case metadata: the single source for the catalog, the traceability matrix and Allure labels.

Every test must be decorated::

    @case(
        id="TC-PET-ADD-001", title="Add a valid pet", priority="P0",
        requirement="RQ-PET-ADD", risks=("R-06",),
    )
    @pytest.mark.functional
    def test_add_valid_pet(client): ...

Known defects are declared with :func:`known_bug`; the plugin turns it into ``xfail(strict=True)``.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import pytest

CASE_ID = re.compile(r"^TC-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}$")
PRIORITIES = ("P0", "P1", "P2", "P3")
LEVELS = ("smoke", "contract", "functional", "integration")


@dataclass(frozen=True)
class CaseMeta:
    """Metadata of one test case."""

    id: str
    title: str
    priority: str
    requirement: str
    risks: tuple[str, ...]
    defects: tuple[str, ...]


def case(
    *,
    id: str,  # noqa: A002 - the keyword reads as ``@case(id="TC-…")`` by design
    title: str,
    priority: str,
    requirement: str,
    risks: Sequence[str] = (),
    defects: Sequence[str] = (),
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Attach case metadata to a test function (validated at collection time by the plugin)."""
    if not CASE_ID.match(id):
        raise ValueError(f"{id!r} is not a valid case id (expected like TC-PET-ADD-001)")
    if priority not in PRIORITIES:
        raise ValueError(f"{id}: priority must be one of {PRIORITIES}")

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        if hasattr(fn, "__case__"):
            raise ValueError(f"{id}: @case is applied twice to {fn.__name__}")
        fn.__case__ = CaseMeta(  # type: ignore[attr-defined]
            id=id,
            title=title,
            priority=priority,
            requirement=requirement,
            risks=tuple(risks),
            defects=tuple(defects),
        )
        return fn

    return decorator


def known_bug(defect_id: str, *, reason: str = "") -> pytest.MarkDecorator:
    """Mark a test as failing because of a known, filed defect (becomes ``xfail(strict=True)``)."""
    return pytest.mark.known_bug(defect_id, reason=reason)


def case_of(item: pytest.Item) -> CaseMeta | None:
    """Case metadata attached to ``item`` or ``None``."""
    fn = getattr(item, "function", None)
    meta = getattr(fn, "__case__", None)
    return meta if isinstance(meta, CaseMeta) else None
