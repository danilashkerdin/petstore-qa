/**
 * Release gate as code: the exit criteria of docs/01-test-strategy.md §10, evaluated from artefacts.
 *
 *   npx tsx scripts/release-gate.ts --gate reports/gate.json --coverage reports/api-coverage.json
 *       [--mutation reports/mutation.json] [--load reports/k6-summary.json] [--strict] [--reports reports]
 *
 * Checks (n/a when the input is absent): p0-defects, gate-tests, api-coverage, docs-fresh, mutation, load.
 * Exit code: 0 when the report was produced (also on FAIL), 1 on FAIL with ``--strict``, 2 when an input cannot be read.
 * Also writes a shields.io endpoint badge (badge.json) for the README.
 */
import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { arg, readJson } from '../src/qa/cli.js';
import { loadDefects } from '../src/qa/defects.js';

const HANDLED = new Set(['fixed', 'closed', 'accepted-risk']);
const P0 = new Set(['blocker', 'critical']);

interface Check {
  id: string;
  title: string;
  status: 'PASS' | 'FAIL' | 'n/a';
  details: string;
}

/** A JSON input; a file that cannot be read is a pipeline problem, not a verdict → exit 2. */
function input<T>(path: string | undefined, flag: string): T | undefined {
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

/** [total, failed] from a Playwright JSON report (expected failures count as passed). */
function fromPlaywrightJson(path?: string): [number, number] {
  const stats = input<{ stats: { expected: number; unexpected: number; flaky: number } }>(
    path,
    'gate',
  )?.stats;
  return stats ? [stats.expected + stats.unexpected + stats.flaky, stats.unexpected + stats.flaky] : [0, 0];
}

const check = (id: string, title: string, ok: boolean | undefined, details: string): Check => ({
  id,
  title,
  status: ok === undefined ? 'n/a' : ok ? 'PASS' : 'FAIL',
  details,
});

function evaluate(): Check[] {
  const open = [...loadDefects().values()]
    .filter((c) => P0.has(c.severity) && !HANDLED.has(c.status))
    .map((c) => c.id)
    .sort();
  const gatePath = arg('--gate');
  const [cases, failed] = fromPlaywrightJson(gatePath);
  const cov = input<{ covered: number; totalOperations: number }>(arg('--coverage'), 'coverage');
  const mutation = input<{ name: string; killed: boolean }[]>(arg('--mutation'), 'mutation');
  const load = input<{ thresholds?: Record<string, { ok: boolean }> }>(arg('--load'), 'load');
  let docsOk: boolean | undefined;
  try {
    execFileSync('npx', ['tsx', 'scripts/generate-docs.ts', '--check'], { stdio: 'ignore' });
    docsOk = true;
  } catch {
    docsOk = false;
  }
  const loadThresholds = load?.thresholds ? Object.values(load.thresholds).every((t) => t.ok) : undefined;
  const survived = mutation?.filter((m) => !m.killed).map((m) => m.name);
  return [
    check(
      'p0-defects',
      'No open blocker/critical defects',
      open.length === 0,
      open.length ? `${open.length} open: ${open.join(', ')}` : 'none open',
    ),
    check(
      'gate-tests',
      'PR-gate tests: no failures',
      gatePath ? failed === 0 : undefined,
      gatePath ? `${cases - failed}/${cases} passed` : 'not provided',
    ),
    check(
      'api-coverage',
      'Every contract operation exercised',
      cov ? cov.covered === cov.totalOperations : undefined,
      cov ? `${cov.covered}/${cov.totalOperations}` : 'not provided',
    ),
    check('docs-fresh', 'Generated docs are up to date', docsOk, 'generate-docs --check'),
    check(
      'mutation',
      'All mutations killed, control green',
      mutation ? survived!.length === 0 : undefined,
      mutation ? `${mutation.length - survived!.length}/${mutation.length}` : 'not provided',
    ),
    check(
      'load',
      'k6 thresholds satisfied',
      loadThresholds,
      load
        ? `${Object.values(load.thresholds ?? {}).filter((t) => t.ok).length}/${Object.keys(load.thresholds ?? {}).length} thresholds`
        : 'not provided',
    ),
  ];
}

function markdown(checks: Check[], ok: boolean, summary: string): string {
  const marks: Record<string, string> = { PASS: '🟢', FAIL: '🔴', 'n/a': '⚪' };
  const lines = [
    `## Release gate: ${ok ? '✅' : '❌'} ${summary}`,
    '',
    '| Check | Criterion | Status | Details |',
    '|-------|-----------|--------|---------|',
  ];
  for (const c of checks)
    lines.push(`| \`${c.id}\` | ${c.title} | ${marks[c.status]} ${c.status} | ${c.details} |`);
  lines.push('', 'Criteria: docs/01-test-strategy.md §10. FAIL here describes the *service*, not the tests.');
  return lines.join('\n') + '\n';
}

const checks = evaluate();
const failedChecks = checks.filter((c) => c.status === 'FAIL');
const ok = failedChecks.length === 0;
const summary = ok
  ? 'PASS'
  : `FAIL · ${failedChecks.length} check(s): ${failedChecks.map((c) => c.id).join(', ')}`;
const reports = arg('--reports') ?? 'reports';
mkdirSync(reports, { recursive: true });
writeFileSync(
  `${reports}/release-gate.json`,
  JSON.stringify({ verdict: ok ? 'PASS' : 'FAIL', summary, checks }, null, 2) + '\n',
);
writeFileSync(`${reports}/release-gate.md`, markdown(checks, ok, summary));
writeFileSync(
  `${reports}/badge.json`,
  JSON.stringify({
    schemaVersion: 1,
    label: 'release gate',
    message: summary,
    color: ok ? 'success' : 'critical',
    namedLogo: 'github',
  }) + '\n',
);
console.log(markdown(checks, ok, summary));
process.exit(process.argv.includes('--strict') && !ok ? 1 : 0);
