"""Nightly — property-based fuzzing of the frozen contract with Schemathesis (ADR-008).

Runs on a throw-away container (it mutates state). Fails only on findings that are not in
``fuzz/baseline.json``; findings that disappeared are reported so the baseline can be refreshed.
"""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from petstore_qa import fuzz
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.config import Settings

pytestmark = pytest.mark.nightly_only

MAX_EXAMPLES = 25


def _explain(entries: list[fuzz.BaselineEntry], finding: fuzz.Finding) -> str:
    """Defects or interpretation recorded for a baseline finding."""
    entry = next(
        (e for e in entries if (e.code, e.operation) == (finding.code, finding.operation)), None
    )
    if entry is None:
        return ""
    return ", ".join(entry.defects) or entry.note


def _summary(run: fuzz.FuzzRun, entries: list[fuzz.BaselineEntry], new: set[fuzz.Finding]) -> str:
    lines = [
        f"Schemathesis: {run.test_cases} cases · {len(run.findings)} findings · "
        f"baseline {len(entries)} · seed {run.seed} · new {len(new)}"
    ]
    for f in sorted(run.findings):
        marker = "NEW" if f in new else "known"
        lines.append(
            f"[{marker}] {f.code} {f.operation} — {run.titles.get(f.code, '')} "
            f"({_explain(entries, f)})"
        )
    return "\n".join(lines)


@case(
    id="TC-FZZ-001",
    title="Schemathesis finds nothing new compared to the reviewed baseline",
    priority="P1",
    requirement="RQ-ROB-5XX",
    risks=("R-06", "R-07"),
)
def test_no_new_fuzz_findings(
    app_settings: Settings, tmp_path: Path, client: PetstoreClient
) -> None:
    # `client` performs the readiness check (GET /pet/1) before fuzzing starts
    assert client is not None
    seed, entries = fuzz.load_baseline()
    run = fuzz.run_schemathesis(
        base_url=app_settings.api_url, max_examples=MAX_EXAMPLES, seed=seed, workdir=tmp_path
    )
    assert run.complete, "Schemathesis run did not complete"
    new, gone, unannotated = fuzz.diff(run, entries)
    assert not unannotated, "baseline entries without defects/note: " + ", ".join(unannotated)
    allure.attach(
        _summary(run, entries, set(new)),
        name="schemathesis-summary",
        attachment_type=allure.attachment_type.TEXT,
    )
    if gone:
        allure.attach(
            "\n".join(f"{f.code} {f.operation}" for f in gone),
            name="gone-findings (refresh fuzz/baseline.json)",
            attachment_type=allure.attachment_type.TEXT,
        )
    assert not new, "New fuzz findings (not in fuzz/baseline.json):\n" + "\n".join(
        f"  {f.code} {f.operation} — {run.titles.get(f.code, '')}" for f in new
    )
