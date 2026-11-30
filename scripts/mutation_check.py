"""Mutation control: run the suite against the real service through a mutating proxy.

Every mutation must make the suite fail; the ``none`` control must stay green. Prints a table,
writes reports/mutation.{json,md} and exits 1 when a mutation survives or the control fails.

    python scripts/mutation_check.py                     # all mutations
    python scripts/mutation_check.py --only drop-field   # subset (debugging)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

from petstore_qa import mutation
from petstore_qa.config import settings

#: fast, contract-focused targets: smoke + response conformance + HTTP semantics
TARGETS = [
    "tests/l0_smoke",
    "tests/l1_contract/test_response_conformance.py",
    "tests/l1_contract/test_http_semantics.py",
]


@dataclass
class Result:
    name: str
    description: str
    tests: int
    failed: int
    killed: bool
    sample: list[str]


def _run_suite(base_url: str, junit: Path) -> tuple[int, int, list[str]]:
    env = {**os.environ, "PETSTORE_BASE_URL": base_url}
    env.pop("PETSTORE_REQUIRE_API_COVERAGE", None)
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        *TARGETS,
        "-q",
        "-p",
        "no:allure_pytest",
        "-p",
        "no:cacheprovider",
        "-o",
        "addopts=",
        f"--junitxml={junit}",
    ]
    subprocess.run(cmd, env=env, check=False, capture_output=True, text=True)
    root = ET.parse(junit).getroot()
    cases = root.iter("testcase")
    failed = [c for c in cases if c.find("failure") is not None or c.find("error") is not None]
    total = int(root.get("tests", 0)) if root.get("tests") else len(list(root.iter("testcase")))
    return total, len(failed), [c.get("name", "") for c in failed[:3]]


def run(only: list[str] | None, workdir: Path) -> list[Result]:
    results = []
    upstream = settings().base_url
    for m in (mutation.CONTROL, *mutation.MUTATIONS):
        if only and m.name not in only:
            continue
        with mutation.mutation_proxy(upstream, m.apply) as url:
            total, failed, sample = _run_suite(url, workdir / f"{m.name}.xml")
        results.append(
            Result(
                name=m.name,
                description=m.description,
                tests=total,
                failed=failed,
                killed=(failed == 0) if m is mutation.CONTROL else (failed > 0),
                sample=sample,
            )
        )
    return results


def markdown(results: list[Result]) -> str:
    lines = [
        "### Mutation control — the suite must fail on a misbehaving service",
        "",
        "| Mutation | What the proxy does | Tests | Failed | Verdict | First failing cases |",
        "|----------|--------------------|------:|-------:|---------|----------------------|",
    ]
    for r in results:
        verdict = (
            "🟢 green (control)"
            if r.name == mutation.CONTROL.name and r.killed
            else ("✅ killed" if r.killed else "❌ SURVIVED")
        )
        lines.append(
            f"| `{r.name}` | {r.description} | {r.tests} | {r.failed} | {verdict} | "
            f"{', '.join(r.sample) or '—'} |"
        )
    mutants = [r for r in results if r.name != mutation.CONTROL.name]
    killed = sum(r.killed for r in mutants)
    lines += ["", f"**Mutation score: {killed}/{len(mutants)}**"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", action="append", help="run only this mutation (repeatable)")
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    args.reports.mkdir(parents=True, exist_ok=True)
    results = run(args.only, args.reports)
    (args.reports / "mutation.json").write_text(
        json.dumps([asdict(r) for r in results], indent=2) + "\n"
    )
    (args.reports / "mutation.md").write_text(markdown(results))
    print(markdown(results))
    control = next(r for r in results if r.name == mutation.CONTROL.name)
    if not control.killed:
        print("control run failed: the proxy itself breaks the suite", file=sys.stderr)
        return 2
    return 0 if all(r.killed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
