"""GitHub step summary from junit XML files + API coverage markdown (CI only).

Usage: python scripts/ci_summary.py reports/junit-*.xml ... [--coverage reports/api-coverage.md]
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BADGE = {"pass": "🟢", "fail": "🔴", "warn": "🟡"}


def _count(suite: ET.Element, key: str) -> int:
    return int(suite.get(key, 0))


def suite_row(path: Path) -> str:
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        return f"| {path.name} | — | — | — | — | — |"
    tests, failures, errors, skipped = (
        _count(suite, k) for k in ("tests", "failures", "errors", "skipped")
    )
    time_ = float(suite.get("time", 0))
    status = BADGE["pass"] if failures + errors == 0 else BADGE["fail"]
    cells = [
        f"`{path.name}`",
        str(tests),
        str(failures),
        str(errors),
        str(skipped),
        f"{time_:.1f} s",
        status,
    ]
    return "| " + " | ".join(cells) + " |"


def main(argv: list[str]) -> int:
    coverage: Path | None = None
    if "--coverage" in argv:
        coverage = Path(argv[argv.index("--coverage") + 1])
        argv = argv[: argv.index("--coverage")]
    files = [Path(a) for a in argv]
    print("## Test run\n")
    print("| JUnit | Tests | Failures | Errors | Skipped | Time | |")
    print("|-------|-------|----------|-------|---------|------|-|")
    for f in files:
        if f.exists():
            print(suite_row(f))
    if coverage and coverage.exists():
        print("\n" + coverage.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
