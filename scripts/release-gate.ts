/**
 * Release gate as code: the exit criteria of docs/01-test-strategy.md §10, evaluated from artefacts.
 *
 *   npx tsx scripts/release-gate.ts --gate reports/gate.json --coverage reports/api-coverage.json
 *       [--mutation reports/mutation.json] [--load reports/load-summary.json] [--strict] [--reports reports]
 *
 * A missing input makes its check ``n/a``. Exit code: 0 whenever the report was produced (also on FAIL),
 * 1 on FAIL with ``--strict``, 2 when an input cannot be read. Writes release-gate.{json,md} and the
 * shields.io endpoint badge (badge.json) shown in the README.
 */
import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { arg, readJson } from '../src/qa/cli.js';
import { loadDefects, type Defect } from '../src/qa/defects.js';

/** statuses that answer a blocker/critical defect: the release verdict does not wait for it any more */
const ANSWERED = new Set(['fixed', 'closed', 'accepted-risk']);
const P0 = new Set(['blocker', 'critical']);

interface Check {
  id: string;
  title: string;
  status: 'PASS' | 'FAIL' | 'n/a';
  details: string;
}
type Row = [id: string, title: string, ok: boolean | undefined, details: string];

/** An input file: ``undefined`` when the option is absent, exit 2 when the file cannot be read. */
function input<T>(flag: string): T | undefined {
  const path = arg(`--${flag}`);
  if (!path) return undefined;
  try {
    return readJson<T>(path);
  } catch (error) {
    const reason = error instanceof Error ? error.message : 'unknown error';
    console.error(
      `cannot read --${flag} ${path}: ${reason} — is the job that produces it green, and is its artifact uploaded?`,
    );
    process.exit(2);
  }
}

function docsFresh(): boolean {
  try {
    execFileSync('npx', ['tsx', 'scripts/generate-docs.ts', '--check'], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
}

function evaluate(): Check[] {
  const p0 = [...loadDefects().values()].filter((c) => P0.has(c.severity));
  const by = (pred: (c: Defect) => boolean): string[] =>
    p0
      .filter(pred)
      .map((c) => c.id)
      .sort();
  const accepted = by((c) => c.status === 'accepted-risk');
  const open = by((c) => !ANSWERED.has(c.status));
  const list = (ids: string[]): string => ids.join(', ') || '—';

  const stats = input<{ stats: { expected: number; unexpected: number; flaky: number } }>('gate')?.stats;
  const total = stats ? stats.expected + stats.unexpected + stats.flaky : 0;
  const failed = stats ? stats.unexpected + stats.flaky : 0;
  const cov = input<{ covered: number; totalOperations: number }>('coverage');
  const mutations = input<{ name: string; killed: boolean }[]>('mutation');
  const thresholds = input<{ thresholds: Record<string, { ok: boolean }> }>('load')?.thresholds;
  const loadChecks = Object.values(thresholds ?? {});
  const provided = <T>(value: T | undefined, text: (value: T) => string): string =>
    value === undefined ? 'not provided' : text(value);

  const rows: Row[] = [
    [
      'p0-defects',
      'No unaccepted blocker/critical defects',
      open.length === 0,
      `accepted-risk: ${list(accepted)} · open: ${list(open)}`,
    ],
    [
      'gate-tests',
      'PR-gate tests: no failures',
      stats ? failed === 0 : undefined,
      provided(stats, () => `${total - failed}/${total} passed`),
    ],
    [
      'api-coverage',
      'Every contract operation exercised',
      cov ? cov.covered === cov.totalOperations : undefined,
      provided(cov, (c) => `${c.covered}/${c.totalOperations}`),
    ],
    ['docs-fresh', 'Generated docs are up to date', docsFresh(), 'generate-docs --check'],
    [
      'mutation',
      'All mutations killed, control green',
      mutations ? mutations.every((m) => m.killed) : undefined,
      provided(mutations, (m) => `${m.filter((x) => x.killed).length}/${m.length}`),
    ],
    [
      'load',
      'k6 thresholds satisfied',
      thresholds ? loadChecks.every((t) => t.ok) : undefined,
      provided(
        thresholds,
        (t) => `${loadChecks.filter((t) => t.ok).length}/${Object.keys(t).length} thresholds`,
      ),
    ],
  ];
  return rows.map(([id, title, passed, details]) => ({
    id,
    title,
    status: passed === undefined ? 'n/a' : passed ? 'PASS' : 'FAIL',
    details,
  }));
}

function markdown(checks: Check[], ok: boolean, summary: string): string {
  const marks: Record<Check['status'], string> = { PASS: '🟢', FAIL: '🔴', 'n/a': '⚪' };
  const table = checks.map(
    (c) => `| \`${c.id}\` | ${c.title} | ${marks[c.status]} ${c.status} | ${c.details} |`,
  );
  return (
    [
      `## Release gate: ${ok ? '✅' : '❌'} ${summary}`,
      '',
      '| Check | Criterion | Status | Details |',
      '|-------|-----------|--------|---------|',
      ...table,
      '',
      'Criteria: docs/01-test-strategy.md §10. FAIL here describes the *service*, not the tests.',
    ].join('\n') + '\n'
  );
}

/** inputs every invocation must bring: without them the verdict is INCOMPLETE, never a green PASS */
const CORE = ['gate-tests', 'api-coverage', 'mutation'];

const checks = evaluate();
const failed = checks.filter((c) => c.status === 'FAIL').map((c) => c.id);
const missing = checks.filter((c) => c.status === 'n/a' && CORE.includes(c.id)).map((c) => c.id);
const verdict = failed.length ? 'FAIL' : missing.length ? 'INCOMPLETE' : 'PASS';
const summary =
  verdict === 'PASS'
    ? 'PASS'
    : `${verdict} · ${failed.length ? `failed: ${failed.join(', ')}` : `no input: ${missing.join(', ')}`}`;
const ok = verdict === 'PASS';
const color = { PASS: 'success', INCOMPLETE: 'orange', FAIL: 'critical' }[verdict];
const reports = arg('--reports') ?? 'reports';
const files = {
  'release-gate.json': JSON.stringify({ verdict, summary, checks }, null, 2),
  'release-gate.md': markdown(checks, ok, summary),
  'badge.json': JSON.stringify({
    schemaVersion: 1,
    label: 'release gate',
    message: summary,
    color,
    namedLogo: 'github',
  }),
};
mkdirSync(reports, { recursive: true });
for (const [name, content] of Object.entries(files)) writeFileSync(`${reports}/${name}`, content + '\n');
console.log(files['release-gate.md']);
process.exit(process.argv.includes('--strict') && !ok ? 1 : 0);
