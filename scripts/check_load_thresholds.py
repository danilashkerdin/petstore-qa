"""Validate Locust CSV statistics against load/thresholds.json.

python scripts/check_load_thresholds.py load/reports   # expects load/reports/load_stats.csv
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    reports_dir = Path(argv[0] if argv else "load/reports")
    stats_path = reports_dir / "load_stats.csv"
    thresholds = json.loads(
        (Path(__file__).resolve().parents[1] / "load" / "thresholds.json").read_text()
    )
    if not stats_path.exists():
        print(f"missing {stats_path}", file=sys.stderr)
        return 2
    rows = list(csv.DictReader(stats_path.open(newline="", encoding="utf-8")))
    aggregate = next((r for r in rows if r["Name"] == "Aggregated"), None)
    if aggregate is None:
        print("no 'Aggregated' row in locust stats", file=sys.stderr)
        return 2
    requests = int(aggregate["Request Count"])
    failures = int(aggregate["Failure Count"])
    p95 = float(aggregate["95%"])
    rps = float(aggregate["Requests/s"])
    error_rate = 100.0 * failures / requests if requests else 0.0
    problems = []
    if p95 > thresholds["p95_ms"]:
        problems.append(f"p95 {p95:.0f} ms > {thresholds['p95_ms']} ms")
    if error_rate > thresholds["error_rate_pct"]:
        problems.append(f"error rate {error_rate:.2f} % > {thresholds['error_rate_pct']} %")
    if rps < thresholds["min_rps"]:
        problems.append(f"throughput {rps:.0f} req/s < {thresholds['min_rps']}")
    print(
        f"requests={requests} failures={failures} p95={p95:.0f} ms "
        f"rps={rps:.0f} error_rate={error_rate:.2f} %"
    )
    for name in ("GET /pet/{id}", "GET /pet/findByStatus", "POST /store/order", "POST /pet"):
        row = next((r for r in rows if r["Name"] == name), None)
        if row:
            print(
                f"  {name:24} n={row['Request Count']:>5} p50={row['50%']:>5} ms "
                f"p95={row['95%']:>5} ms fail={row['Failure Count']}"
            )
    if problems:
        print("THRESHOLDS VIOLATED: " + "; ".join(problems), file=sys.stderr)
        return 1
    print("thresholds OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
