"""Per-run unique identifiers (ADR-003: the service has one shared in-memory store).

Every run gets a random 8-digit ``seed`` (or ``PETSTORE_RUN_SEED``). Identifiers are
``seed * 10_000 + n`` — a run never collides with another run that started on the same
container, and a failing run can be reproduced by pinning the seed.
"""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from itertools import count

SPACE = 10_000
_SEED_MIN = 10_000_000
_SEED_MAX = 99_999_999


class RunIds:
    """Deterministic, collision-free generator of ``int64`` ids and usernames for one run."""

    def __init__(self, seed: int) -> None:
        if not _SEED_MIN <= seed <= _SEED_MAX:
            raise ValueError(f"seed must be in [{_SEED_MIN}, {_SEED_MAX}], got {seed}")
        self.seed = seed
        self._counter: Iterator[int] = count()

    @classmethod
    def create(cls, seed: int | None = None) -> RunIds:
        """New generator; ``seed=None`` draws a random one."""
        if seed is None:
            seed = secrets.randbelow(_SEED_MAX - _SEED_MIN + 1) + _SEED_MIN
        return cls(seed)

    def next(self) -> int:
        """Next unique ``int64`` identifier (fits in ``seed * 10_000 + 9_999``)."""
        return self.seed * SPACE + next(self._counter)

    def username(self, prefix: str = "u") -> str:
        """Unique username (ASCII only: safe for any client and readable in reports)."""
        return f"qa_{prefix}_{self.seed}_{next(self._counter)}"

    def tag(self) -> str:
        """Unique tag name."""
        return f"qa-tag-{self.seed}-{next(self._counter)}"

    def name(self, prefix: str) -> str:
        """Unique display name for pets / users."""
        return f"{prefix}-{self.seed}-{next(self._counter)}"

    def __str__(self) -> str:
        return f"RunIds(seed={self.seed})"
