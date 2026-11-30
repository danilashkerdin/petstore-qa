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
from dataclasses import dataclass, replace
from typing import Any

import pytest

CASE_ID = re.compile(r"^TC-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}$")
PRIORITIES = ("P0", "P1", "P2", "P3")
LEVELS = ("smoke", "contract", "functional", "integration")


@dataclass(frozen=True)
class CaseMeta:
    """Metadata of one test case; ``requirement``/``risks`` may come from the module ``CASE``."""

    id: str
    title: str
    priority: str
    requirement: str | None
    risks: tuple[str, ...] | None
    defects: tuple[str, ...] = ()

    def resolved(self, defaults: dict[str, Any]) -> CaseMeta:
        """Apply module-level defaults for fields the decorator left unset."""
        return replace(
            self,
            requirement=self.requirement or defaults.get("requirement"),
            risks=self.risks if self.risks is not None else tuple(defaults.get("risks", ())),
        )


def case(
    id: str,  # noqa: A002 - reads as ``@case("TC-…", "Title", "P0", …)`` by design
    title: str,
    priority: str,
    *,
    requirement: str | None = None,
    risks: Sequence[str] | None = None,
    defects: Sequence[str] = (),
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Attach case metadata to a test function.

    ``requirement`` and ``risks`` default to the module-level ``CASE`` dict (see :func:`case_of`);
    a test that belongs to another requirement passes it explicitly.
    """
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
            risks=tuple(risks) if risks is not None else None,
            defects=tuple(defects),
        )
        return fn

    return decorator


def known_bug(defect_id: str, *, reason: str = "") -> pytest.MarkDecorator:
    """Mark a test as failing because of a known, filed defect (becomes ``xfail(strict=True)``)."""
    return pytest.mark.known_bug(defect_id, reason=reason)


def case_of(item: pytest.Item) -> CaseMeta | None:
    """Case metadata attached to ``item`` with module-level ``CASE`` defaults applied."""
    meta = getattr(getattr(item, "function", None), "__case__", None)
    if not isinstance(meta, CaseMeta):
        return None
    module_defaults = getattr(getattr(item, "module", None), "CASE", {})
    return meta.resolved(module_defaults)
