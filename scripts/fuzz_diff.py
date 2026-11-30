"""Run Schemathesis against the live service and diff with fuzz/baseline.json.

python scripts/fuzz_diff.py                     # exit 1 on new findings
python scripts/fuzz_diff.py --update-baseline   # rewrite the baseline (annotate new entries!)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from petstore_qa import fuzz
from petstore_qa.config import settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update-baseline", action="store_true", help="rewrite fuzz/baseline.json")
    parser.add_argument("--max-examples", type=int, default=25)
    parser.add_argument("--workdir", type=Path, default=Path("reports/fuzz"))
    args = parser.parse_args(argv)

    seed, entries = fuzz.load_baseline()
    run = fuzz.run_schemathesis(
        base_url=settings().api_url, max_examples=args.max_examples, seed=seed, workdir=args.workdir
    )
    if not run.complete:
        print("Schemathesis run did not complete", file=sys.stderr)
        return 2
    if args.update_baseline:
        fuzz.save_baseline(run.findings, run.titles, int(seed) if seed else None)
        print(f"baseline rewritten: {len(run.findings)} entries — annotate 'TODO annotate' entries")
        return 0
    new, gone, unannotated = fuzz.diff(run, entries)
    print(
        f"cases={run.test_cases} findings={len(run.findings)} baseline={len(entries)} "
        f"new={len(new)} gone={len(gone)}"
    )
    for f in new:
        print(f"  NEW  {f.code} {f.operation} — {run.titles.get(f.code, '')}")
    for f in gone:
        print(f"  gone {f.code} {f.operation}")
    for entry in unannotated:
        print(f"  UNANNOTATED {entry}")
    return 1 if new or unannotated else 0


if __name__ == "__main__":
    raise SystemExit(main())
