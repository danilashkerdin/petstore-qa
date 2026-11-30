"""Endpoint coverage: which of the 19 contract operations a test run actually exercised.

Every request made through :class:`~petstore_qa.client.PetstoreClient` is matched against the
contract's path templates (``/pet/{petId}`` etc.). At the end of a run the plugin writes
``reports/api-coverage.{json,md}``, prints a summary and — when ``PETSTORE_REQUIRE_API_COVERAGE=1``
(CI gate) — fails the session if any operation was not exercised.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from petstore_qa import contract
from petstore_qa.config import settings

UNKNOWN = "(unmatched)"


@dataclass
class CoverageReport:
    """Snapshot of what was exercised."""

    calls: dict[str, int]
    unmatched: dict[str, int]
    total_operations: int

    @property
    def covered(self) -> list[str]:
        """Keys of operations exercised at least once (document order)."""
        return [op.key for op in contract.operations() if self.calls.get(op.key)]

    @property
    def uncovered(self) -> list[str]:
        """Keys of operations never exercised (document order)."""
        return [op.key for op in contract.operations() if not self.calls.get(op.key)]

    @property
    def percent(self) -> float:
        """Share of contract operations exercised, 0..100."""
        return 100.0 * len(self.covered) / self.total_operations if self.total_operations else 100.0

    def to_dict(self) -> dict[str, object]:
        """JSON-friendly representation."""
        return {
            "total_operations": self.total_operations,
            "covered": len(self.covered),
            "percent": round(self.percent, 1),
            "uncovered": self.uncovered,
            "calls": self.calls,
            "unmatched": self.unmatched,
        }

    def to_markdown(self) -> str:
        """GitHub-flavoured markdown table."""
        lines = [
            f"### API coverage by contract operation: {len(self.covered)}/{self.total_operations} "
            f"({self.percent:.0f} %)",
            "",
            "| Operation | operationId | Calls | Status |",
            "|-----------|-------------|------|--------|",
        ]
        for op in contract.operations():
            req = contract.load_spec()["paths"][op.path][op.method].get("operationId", "")
            calls = self.calls.get(op.key, 0)
            status = "✅" if calls else "❌ not exercised"
            lines.append(f"| `{op.key}` | `{req}` | {calls} | {status} |")
        if self.unmatched:
            lines += ["", "Requests that matched no contract operation:", ""]
            lines += [f"- `{k}` x{v}" for k, v in sorted(self.unmatched.items())]
        return "\n".join(lines) + "\n"


@lru_cache(maxsize=1)
def _matchers() -> tuple[tuple[re.Pattern[str], contract.Operation], ...]:
    """Regex per operation, most specific (most literal segments) first."""
    compiled: list[tuple[int, re.Pattern[str], contract.Operation]] = []
    for op in contract.operations():
        pattern = "^" + re.sub(r"\{[^/]+\}", r"[^/]+", op.path) + "$"
        literals = sum(1 for seg in op.path.split("/") if seg and not seg.startswith("{"))
        compiled.append((-literals, re.compile(pattern), op))
    return tuple((rx, op) for _, rx, op in sorted(compiled, key=lambda t: (t[0], t[2].path)))


class ApiCoverage:
    """Accumulates calls per contract operation."""

    def __init__(self) -> None:
        self._calls: Counter[str] = Counter()
        self._unmatched: Counter[str] = Counter()
        self._prefix = settings().api_prefix

    def reset(self) -> None:
        """Forget everything (between sessions)."""
        self._calls.clear()
        self._unmatched.clear()

    def record(self, method: str, path: str) -> None:
        """Record one request: ``method`` + URL path (with or without the API prefix)."""
        if path.startswith(self._prefix):
            path = path[len(self._prefix) :] or "/"
        else:
            self._unmatched[f"{method.upper()} {path} (outside API)"] += 1
            return
        for rx, op in _matchers():
            if op.method == method.lower() and rx.match(path):
                self._calls[op.key] += 1
                return
        self._unmatched[f"{method.upper()} {path}"] += 1

    def report(self) -> CoverageReport:
        """Snapshot of the current counters."""
        return CoverageReport(
            calls=dict(sorted(self._calls.items())),
            unmatched=dict(sorted(self._unmatched.items())),
            total_operations=len(contract.operations()),
        )

    def write(self, directory: Path) -> tuple[Path, Path]:
        """Write ``api-coverage.json`` and ``api-coverage.md`` into ``directory``."""
        directory.mkdir(parents=True, exist_ok=True)
        report = self.report()
        json_path = directory / "api-coverage.json"
        md_path = directory / "api-coverage.md"
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        md_path.write_text(report.to_markdown(), encoding="utf-8")
        return json_path, md_path


#: process-wide accumulator used by the client and the pytest plugin
COVERAGE = ApiCoverage()
