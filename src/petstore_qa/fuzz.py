"""Contract fuzzing with Schemathesis + baseline diff (ADR-008).

Schemathesis is driven through its CLI (the most stable interface) with a JSON run report and
Allure results. Findings are normalised to ``(code, operation)`` pairs and compared with
``fuzz/baseline.json``: every baseline entry names the defect(s) it belongs to; the nightly run
fails only on findings that are *not* in the baseline.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from petstore_qa import contract

BASELINE_PATH = contract.REPO_ROOT / "fuzz" / "baseline.json"


@dataclass(frozen=True, order=True)
class Finding:
    """One class of failures found on one operation."""

    code: str
    operation: str

    @property
    def key(self) -> str:
        return f"{self.code} {self.operation}"


@dataclass(frozen=True)
class FuzzRun:
    """Outcome of one Schemathesis run."""

    findings: frozenset[Finding]
    titles: dict[str, str]
    test_cases: int
    seed: str | None
    complete: bool


def run_schemathesis(
    *,
    base_url: str,
    max_examples: int = 25,
    seed: int | None = None,
    workdir: Path,
    checks: str = "all",
) -> FuzzRun:
    """Run ``schemathesis run`` against the frozen contract; returns normalised findings."""
    workdir.mkdir(parents=True, exist_ok=True)
    report = workdir / "schemathesis.json"
    allure_dir = workdir / "allure-results"
    cmd = [
        str(Path(sys.executable).with_name("schemathesis")),  # console script of the active venv
        "run",
        str(contract.CONTRACT_PATH),
        f"--url={base_url}",
        f"--checks={checks}",
        f"--max-examples={max_examples}",
        "--report=json",
        f"--report-json-path={report}",
        f"--report-allure-path={allure_dir}",
        # make the executed example set independent of machine speed: no "too slow" early stops
        "--suppress-health-check=too_slow,data_too_large,large_base_example",
    ]
    if seed is not None:
        cmd.append(f"--seed={seed}")
    subprocess.run(cmd, check=False, capture_output=True, text=True)
    return parse_report(report)


def parse_report(report: Path) -> FuzzRun:
    """Normalise Schemathesis' JSON run report into :class:`FuzzRun`."""
    data = json.loads(report.read_text(encoding="utf-8"))
    findings: set[Finding] = set()
    titles: dict[str, str] = {}
    for failure in data.get("failures", []):
        code = str(failure["code"])
        titles[code] = str(failure["title"])
        for operation in failure["operations"]:
            findings.add(Finding(code, operation))
    return FuzzRun(
        findings=frozenset(findings),
        titles=titles,
        test_cases=int(data.get("test_cases", {}).get("generated", 0)),
        seed=str(data["seed"]) if data.get("seed") else None,
        complete=bool(data.get("complete", False)),
    )


# ----------------------------------------------------------------------------- baseline
@dataclass(frozen=True)
class BaselineEntry:
    code: str
    operation: str
    defects: tuple[str, ...]
    note: str = ""


def load_baseline(path: Path = BASELINE_PATH) -> tuple[int | None, list[BaselineEntry]]:
    """(seed, entries) from the baseline file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = [
        BaselineEntry(
            str(e["code"]), e["operation"], tuple(e.get("defects", ())), str(e.get("note", ""))
        )
        for e in data["findings"]
    ]
    return (int(data["seed"]) if data.get("seed") else None), entries


def save_baseline(
    findings: frozenset[Finding],
    titles: dict[str, str],
    seed: int | None,
    path: Path = BASELINE_PATH,
) -> None:
    """Rewrite the baseline, keeping defect annotations of known entries."""
    previous = load_baseline(path)[1] if path.exists() else []
    annotated = {(e.code, e.operation): e for e in previous}
    entries = []
    for f in sorted(findings):
        known = annotated.get((f.code, f.operation))
        entries.append(
            {
                "code": f.code,
                "title": titles.get(f.code, ""),
                "operation": f.operation,
                "defects": list(known.defects) if known else [],
                "note": known.note if known else "TODO annotate",
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"seed": seed, "findings": entries}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def diff(
    run: FuzzRun, entries: list[BaselineEntry]
) -> tuple[list[Finding], list[Finding], list[str]]:
    """(new findings, gone findings, unannotated baseline entries)."""
    known = {Finding(e.code, e.operation) for e in entries}
    new = sorted(run.findings - known)
    gone = sorted(known - run.findings)
    unannotated = [f"{e.code} {e.operation}" for e in entries if not e.defects and not e.note]
    return new, gone, unannotated
