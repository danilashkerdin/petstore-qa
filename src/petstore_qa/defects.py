"""Defect cards as code (ADR-002).

A card is ``docs/defects/DEF-NNN-slug.md`` with YAML front matter::

    ---
    id: DEF-001
    title: User store is permanently broken by a user without username
    severity: blocker      # blocker | critical | major | minor
    priority: P0           # P0..P3
    type: implementation   # implementation | contract
    status: open           # open | in-progress | fixed | accepted-risk | rejected | closed
    zone: Z2
    requirements: [RQ-USR-CRT]
    found_by: [TC-PSN-001]
    issue: 0               # GitHub issue number, filled in by scripts/sync_defects.py
    ---

Everything below the front matter is the human-readable description.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from petstore_qa import contract

DEFECTS_DIR = contract.REPO_ROOT / "docs" / "defects"
SEVERITIES = ("blocker", "critical", "major", "minor")
PRIORITIES = ("P0", "P1", "P2", "P3")
TYPES = ("implementation", "contract")
STATUSES = ("open", "in-progress", "fixed", "accepted-risk", "rejected", "closed")


@dataclass(frozen=True)
class Defect:
    """One parsed defect card."""

    id: str
    title: str
    severity: str
    priority: str
    type: str
    status: str
    zone: str
    requirements: tuple[str, ...] = ()
    found_by: tuple[str, ...] = ()
    issue: int = 0
    path: Path = field(default_factory=Path)
    body: str = ""

    @property
    def is_open(self) -> bool:
        """Whether the defect still applies (can be referenced by ``@known_bug``)."""
        return self.status in ("open", "in-progress")


def parse_card(text: str, path: Path) -> Defect:
    """Parse one card; raises ``ValueError`` with a clear message when the card is malformed."""
    parts = text.split("---", 2)
    if len(parts) < 3 or parts[0].strip():
        raise ValueError(f"{path.name}: expected YAML front matter between '---' markers")
    meta: dict[str, Any] = yaml.safe_load(parts[1]) or {}
    unknown = set(meta) - {
        "id",
        "title",
        "severity",
        "priority",
        "type",
        "status",
        "zone",
        "requirements",
        "found_by",
        "issue",
    }
    if unknown:
        raise ValueError(f"{path.name}: unknown front matter keys {sorted(unknown)}")
    for key in ("id", "title", "severity", "priority", "type", "status", "zone"):
        if not meta.get(key):
            raise ValueError(f"{path.name}: front matter key {key!r} is required")
    if meta["severity"] not in SEVERITIES:
        raise ValueError(f"{path.name}: severity must be one of {SEVERITIES}")
    if meta["priority"] not in PRIORITIES:
        raise ValueError(f"{path.name}: priority must be one of {PRIORITIES}")
    if meta["type"] not in TYPES:
        raise ValueError(f"{path.name}: type must be one of {TYPES}")
    if meta["status"] not in STATUSES:
        raise ValueError(f"{path.name}: status must be one of {STATUSES}")
    if not path.name.startswith(f"{meta['id']}-"):
        raise ValueError(f"{path.name}: file name must start with the id '{meta['id']}-'")
    return Defect(
        id=str(meta["id"]),
        title=str(meta["title"]),
        severity=str(meta["severity"]),
        priority=str(meta["priority"]),
        type=str(meta["type"]),
        status=str(meta["status"]),
        zone=str(meta["zone"]),
        requirements=tuple(meta.get("requirements") or ()),
        found_by=tuple(meta.get("found_by") or ()),
        issue=int(meta.get("issue") or 0),
        path=path,
        body=parts[2].strip(),
    )


@lru_cache(maxsize=1)
def load_defects() -> dict[str, Defect]:
    """All cards keyed by id (sorted)."""
    cards: dict[str, Defect] = {}
    for path in sorted(DEFECTS_DIR.glob("DEF-*.md")):
        card = parse_card(path.read_text(encoding="utf-8"), path)
        if card.id in cards:
            raise ValueError(
                f"duplicate defect id {card.id}: {cards[card.id].path.name} and {path.name}"
            )
        cards[card.id] = card
    return cards


def defect(defect_id: str) -> Defect | None:
    """Card by id or ``None``."""
    return load_defects().get(defect_id)


def issue_url(card: Defect, github_url: str) -> str:
    """Link to the GitHub issue when synced, otherwise to the card in the repository."""
    if card.issue:
        return f"{github_url}/issues/{card.issue}"
    return f"{github_url}/blob/main/docs/defects/{card.path.name}"
