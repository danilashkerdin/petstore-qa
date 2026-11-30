"""Release gate as code: exit criteria of docs/01-test-strategy.md §10, from artefacts.

    python scripts/release_gate.py --junit reports/junit-gate.xml \\
        --coverage reports/api-coverage.json [--mutation reports/mutation.json] [--strict]

Checks (reported as ``n/a`` when the input is absent):
* ``p0-defects``   — no open ``blocker``/``critical`` card (``accepted-risk`` counts as handled)
* ``gate-tests``   — the PR-gate junit has no failures/errors
* ``api-coverage`` — every contract operation was exercised (19/19)
* ``docs-fresh``   — generated docs are up to date
* ``mutation``     — every mutation killed, control green
* ``nightly``      — fuzz junit has no failures
* ``load``         — Locust statistics within load/thresholds.json

Exit code: 0 when the report was produced (also on FAIL), 1 on FAIL with ``--strict``.
Also writes a shields.io endpoint badge (``badge.json``) for the README.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

from petstore_qa import defects

ROOT = Path(__file__).resolve().parents[1]
HANDLED = {"fixed", "closed", "accepted-risk"}
P0_SEVERITIES = ("blocker", "critical")


@dataclass
class Check:
    id: str
    title: str
    status: str  # PASS | FAIL | n/a
    details: str


def _junit_failures(path: Path) -> tuple[int, int]:
    root = ET.parse(path).getroot()
    cases = list(root.iter("testcase"))
    failed = sum(1 for c in cases if c.find("failure") is not None or c.find("error") is not None)
    return len(cases), failed


def check_p0() -> Check:
    cards = defects.load_defects().values()
    open_p0 = sorted(c.id for c in cards if c.severity in P0_SEVERITIES and c.status not in HANDLED)
    if open_p0:
        return Check(
            "p0-defects",
            "No open blocker/critical defects",
            "FAIL",
            f"{len(open_p0)} open: {', '.join(open_p0)}",
        )
    return Check("p0-defects", "No open blocker/critical defects", "PASS", "none open")


def check_junit(check_id: str, title: str, path: Path | None) -> Check:
    if path is None:
        return Check(check_id, title, "n/a", "not provided")
    total, failed = _junit_failures(path)
    status = "PASS" if failed == 0 else "FAIL"
    return Check(
        check_id,
        title,
        status,
        f"{total - failed}/{total} passed" if failed == 0 else f"{failed} failed of {total}",
    )


def check_coverage(path: Path | None) -> Check:
    if path is None:
        return Check("api-coverage", "Every contract operation exercised", "n/a", "not provided")
    data = json.loads(path.read_text())
    covered, total = int(data["covered"]), int(data["total_operations"])
    ok = covered == total and total > 0
    return Check(
        "api-coverage",
        "Every contract operation exercised",
        "PASS" if ok else "FAIL",
        f"{covered}/{total}",
    )


def check_mutation(path: Path | None) -> Check:
    if path is None:
        return Check("mutation", "All mutations killed, control green", "n/a", "not provided")
    results = json.loads(path.read_text())
    survived = [r["name"] for r in results if not r["killed"]]
    return Check(
        "mutation",
        "All mutations killed, control green",
        "FAIL" if survived else "PASS",
        f"{len(results) - len(survived)}/{len(results)}",
    )


def check_docs() -> Check:
    code = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_docs.py"), "--check"],
        capture_output=True,
        check=False,
    ).returncode
    return Check(
        "docs-fresh",
        "Generated docs are up to date",
        "PASS" if code == 0 else "FAIL",
        "generate_docs --check" + ("" if code == 0 else " failed"),
    )


def check_load(reports_dir: Path | None) -> Check:
    if reports_dir is None:
        return Check("load", "Locust within thresholds", "n/a", "not provided")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_load_thresholds.py"), str(reports_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    summary = next(
        (line for line in proc.stdout.splitlines() if line.startswith("requests=")),
        proc.stderr.strip(),
    )
    return Check(
        "load", "Locust within thresholds", "PASS" if proc.returncode == 0 else "FAIL", summary
    )


def evaluate(args: argparse.Namespace) -> list[Check]:
    return [
        check_p0(),
        check_junit("gate-tests", "PR-gate tests: no failures", args.junit),
        check_coverage(args.coverage),
        check_docs(),
        check_mutation(args.mutation),
        check_junit("nightly", "Fuzzing: no new findings", args.nightly),
        check_load(args.load),
    ]


def verdict(checks: list[Check]) -> tuple[bool, str]:
    failed = [c for c in checks if c.status == "FAIL"]
    if failed:
        return False, f"FAIL · {len(failed)} check(s): " + ", ".join(c.id for c in failed)
    return True, "PASS"


def markdown(checks: list[Check], ok: bool, summary: str) -> str:
    icon = "✅" if ok else "❌"
    lines = [
        f"## Release gate: {icon} {summary}",
        "",
        "| Check | Criterion | Status | Details |",
        "|-------|-----------|--------|---------|",
    ]
    marks = {"PASS": "🟢", "FAIL": "🔴", "n/a": "⚪"}
    lines += [
        f"| `{c.id}` | {c.title} | {marks[c.status]} {c.status} | {c.details} |" for c in checks
    ]
    lines += [
        "",
        "Criteria: docs/01-test-strategy.md §10. FAIL here describes the *service*, not the tests.",
    ]
    return "\n".join(lines) + "\n"


def badge(ok: bool, summary: str) -> dict[str, object]:
    return {
        "schemaVersion": 1,
        "label": "release gate",
        "message": summary,
        "color": "success" if ok else "critical",
        "namedLogo": "github",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--junit", type=Path, help="PR-gate junit xml")
    parser.add_argument("--coverage", type=Path, help="reports/api-coverage.json of the gate")
    parser.add_argument("--mutation", type=Path, help="reports/mutation.json")
    parser.add_argument("--nightly", type=Path, help="junit xml of the nightly (fuzz) run")
    parser.add_argument("--load", type=Path, help="directory with Locust load_stats.csv")
    parser.add_argument("--strict", action="store_true", help="exit 1 when the verdict is FAIL")
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)

    checks = evaluate(args)
    ok, summary = verdict(checks)
    args.reports.mkdir(parents=True, exist_ok=True)
    (args.reports / "release-gate.json").write_text(
        json.dumps(
            {
                "verdict": "PASS" if ok else "FAIL",
                "summary": summary,
                "checks": [asdict(c) for c in checks],
            },
            indent=2,
        )
        + "\n"
    )
    (args.reports / "release-gate.md").write_text(markdown(checks, ok, summary))
    (args.reports / "badge.json").write_text(json.dumps(badge(ok, summary)) + "\n")
    print(markdown(checks, ok, summary))
    return 1 if (args.strict and not ok) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
