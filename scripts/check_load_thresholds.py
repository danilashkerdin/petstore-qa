"""Validate Locust CSV statistics against hard limits and a perf budget.

    python scripts/check_load_thresholds.py load/reports      # load/thresholds.json + load/baseline.json
    python scripts/check_load_thresholds.py --update-baseline load_stats.csv

Hard limits (load/thresholds.json): aggregate p95, error rate, throughput.
Perf budget (load/baseline.json, reference run on a GitHub-hosted amd64 runner):
p95 of every request <= reference p95 x 3 + 10 ms; aggregate throughput >= half of the reference.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = ROOT / "load" / "thresholds.json"
BASELINE = ROOT / "load" / "baseline.json"
P95_HEADROOM = 3
P95_MARGIN_MS = 10
RPS_FLOOR = 0.5


def read_stats(stats_path: Path) -> list[dict[str, str]]:
    with stats_path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_baseline(stats_path: Path) -> int:
    rows = read_stats(stats_path)
    data = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    data["p95_ms"] = {r["Name"]: int(r["95%"]) for r in rows}
    data["rps"] = float(next(r for r in rows if r["Name"] == "Aggregated")["Requests/s"])
    BASELINE.write_text(json.dumps(data, indent=2) + "\n")
    print(f"baseline rewritten from {stats_path}: {data['p95_ms']} rps={data['rps']:.1f}")
    return 0


def check(reports_dir: Path) -> int:
    stats_path = reports_dir / "load_stats.csv"
    if not stats_path.exists():
        print(f"missing {stats_path}", file=sys.stderr)
        return 2
    rows = read_stats(stats_path)
    aggregate = next((r for r in rows if r["Name"] == "Aggregated"), None)
    if aggregate is None:
        print("no 'Aggregated' row in locust stats", file=sys.stderr)
        return 2
    thresholds = json.loads(THRESHOLDS.read_text())
    requests, failures = int(aggregate["Request Count"]), int(aggregate["Failure Count"])
    p95, rps = float(aggregate["95%"]), float(aggregate["Requests/s"])
    error_rate = 100.0 * failures / requests if requests else 0.0
    print(
        f"requests={requests} failures={failures} p95={p95:.0f} ms rps={rps:.0f} error_rate={error_rate:.2f} %"
    )

    problems: list[str] = []
    if p95 > thresholds["p95_ms"]:
        problems.append(f"p95 {p95:.0f} ms > {thresholds['p95_ms']} ms")
    if error_rate > thresholds["error_rate_pct"]:
        problems.append(f"error rate {error_rate:.2f} % > {thresholds['error_rate_pct']} %")
    if rps < thresholds["min_rps"]:
        problems.append(f"throughput {rps:.0f} req/s < {thresholds['min_rps']}")

    if BASELINE.exists():  # perf budget relative to the reference run
        budget = json.loads(BASELINE.read_text())
        for row in rows:
            ref = budget["p95_ms"].get(row["Name"])
            if ref is None:
                continue
            limit = ref * P95_HEADROOM + P95_MARGIN_MS
            value = int(row["95%"])
            print(
                f"  {row['Name']:24} p50={row['50%']:>4} ms p95={value:>4} ms (budget {limit:>3} ms) fail={row['Failure Count']}"
            )
            if value > limit:
                problems.append(
                    f"p95 {row['Name']} {value} ms > budget {limit} ms (reference {ref} ms)"
                )
        floor = budget["rps"] * RPS_FLOOR
        if rps < floor:
            problems.append(
                f"throughput {rps:.0f} req/s < budget floor {floor:.0f} (reference {budget['rps']:.0f})"
            )

    if problems:
        print("THRESHOLDS VIOLATED: " + "; ".join(problems), file=sys.stderr)
        return 1
    print("thresholds and perf budget OK")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--update-baseline":
        return write_baseline(Path(argv[1]))
    return check(Path(argv[0]) if argv else Path("load/reports"))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
