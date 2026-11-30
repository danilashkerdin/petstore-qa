/**
 * Validate a k6 summary (reports/k6-summary.json) against load/thresholds.json.
 *
 *   npx tsx scripts/check-load.ts [reports/k6-summary.json]
 *
 * Writes reports/load-summary.json — `{ thresholds: { id: { value, limit, ok } } }` — for the release
 * gate (scripts/release-gate.ts --load), and the same verdict as markdown (reports/load-summary.md,
 * also printed) for the CI step summary.
 * Exit 1 when a threshold is violated, 2 when the summary is missing or unreadable.
 */
import { existsSync, writeFileSync } from 'node:fs';
import { readJson } from '../src/qa/cli.js';

interface Thresholds {
  vus: number;
  duration: string;
  p95_ms: number;
  error_rate_pct: number;
  min_rps: number;
}
interface Metric {
  values: Record<string, number>;
}
/** shape of the object k6 passes to `handleSummary` / `--summary-export` */
interface Summary {
  metrics: Record<string, Metric>;
}

const summaryPath = process.argv[2] ?? 'reports/k6-summary.json';
const thresholds = readJson<Thresholds>(new URL('../load/thresholds.json', import.meta.url).pathname);

if (!existsSync(summaryPath)) {
  console.error(`missing ${summaryPath} — run \`npm run load\` first`);
  process.exit(2);
}
let metrics: Record<string, Metric>;
try {
  metrics = readJson<Summary>(summaryPath).metrics;
} catch (error) {
  console.error(
    `${summaryPath} is not a k6 summary: ${error instanceof Error ? error.message : 'unknown error'}`,
  );
  process.exit(2);
}

const requests = metrics.http_reqs?.values.count ?? 0;
const p95 = metrics.http_req_duration?.values['p(95)'] ?? Number.NaN;
const errorRate = (metrics.http_req_failed?.values.rate ?? 1) * 100;
const rps = metrics.http_reqs?.values.rate ?? 0;
const checks = [
  {
    id: 'p95_ms',
    title: 'p95 latency',
    value: p95,
    limit: thresholds.p95_ms,
    unit: 'ms',
    ok: p95 <= thresholds.p95_ms,
  },
  {
    id: 'error_rate_pct',
    title: 'error rate',
    value: errorRate,
    limit: thresholds.error_rate_pct,
    unit: '%',
    ok: errorRate <= thresholds.error_rate_pct,
  },
  {
    id: 'min_rps',
    title: 'throughput',
    value: rps,
    limit: thresholds.min_rps,
    unit: 'req/s',
    ok: rps >= thresholds.min_rps,
  },
];

const fmt = (v: number): string => (Number.isNaN(v) ? 'n/a' : v.toFixed(1));
const lines = [
  `### Load smoke — ${thresholds.vus} VUs × ${thresholds.duration}, ${requests} requests`,
  '',
  '| Metric | Value | Threshold | Verdict |',
  '|--------|------:|-----------|---------|',
  ...checks.map(
    (c) =>
      `| ${c.title} | ${fmt(c.value)} ${c.unit} | ${c.id === 'min_rps' ? '≥' : '≤'} ${c.limit} ${c.unit} | ${c.ok ? '🟢' : '🔴'} |`,
  ),
];
const markdown = lines.join('\n') + '\n';
console.log(markdown);
writeFileSync('reports/load-summary.md', markdown);

writeFileSync(
  'reports/load-summary.json',
  JSON.stringify(
    {
      requests,
      thresholds: Object.fromEntries(checks.map((c) => [c.id, { value: c.value, limit: c.limit, ok: c.ok }])),
    },
    null,
    2,
  ) + '\n',
);
process.exit(checks.every((c) => c.ok) ? 0 : 1);
