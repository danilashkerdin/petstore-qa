/**
 * Mutation control: run smoke + L1 against the real service through a mutating proxy.
 * Every mutation must make the suite fail; the ``none`` control must stay green.
 * Writes reports/mutation.{json,md}, prints the table, exits 1 when a mutation survives.
 */
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { readJson } from '../src/qa/cli.js';
import { CONTROL, MUTATIONS, mutationProxy } from '../src/qa/mutation.js';
import { settings } from '../src/qa/config.js';

const TARGETS = [
  'tests/l0_smoke',
  'tests/l1_contract/response-conformance.spec.ts',
  'tests/l1_contract/http-semantics.spec.ts',
];

interface Result {
  name: string;
  description: string;
  tests: number;
  failed: number;
  killed: boolean;
  sample: string[];
}

// async on purpose: the proxy lives in this process and needs the event loop while Playwright runs
const execFileAsync = promisify(execFile);

async function runSuite(baseUrl: string): Promise<{ tests: number; failed: number; sample: string[] }> {
  mkdirSync('reports', { recursive: true });
  const env: NodeJS.ProcessEnv = {
    ...process.env,
    PETSTORE_BASE_URL: baseUrl,
    PLAYWRIGHT_JSON_OUTPUT_NAME: 'reports/mutation-run.json',
  };
  delete env.PETSTORE_REQUIRE_API_COVERAGE;
  try {
    await execFileAsync('npx', ['playwright', 'test', '--project=gate', '--reporter=json', ...TARGETS], {
      env,
      timeout: 300_000,
    });
  } catch {
    // failures are expected for mutations; the JSON report carries the details
  }
  const report = readJson<{ suites: Suite[] }>('reports/mutation-run.json');
  const failed: string[] = [];
  let tests = 0;
  const walk = (suites: Suite[], path: string): void => {
    for (const s of suites) {
      const here = path ? `${path} › ${s.title}` : s.title;
      for (const spec of s.specs ?? []) {
        for (const t of spec.tests) {
          tests++;
          if (t.status === 'unexpected' || t.status === 'flaky')
            failed.push(here.replace(/^\[[^\]]+\] › /, ''));
        }
      }
      walk(s.suites ?? [], here);
    }
  };
  walk(report.suites, '');
  return { tests, failed: failed.length, sample: [...new Set(failed)].slice(0, 3) };
}

interface Suite {
  title: string;
  specs?: { tests: { status: string }[] }[];
  suites?: Suite[];
}

async function run(): Promise<Result[]> {
  const results: Result[] = [];
  for (const m of [CONTROL, ...MUTATIONS]) {
    const proxy = await mutationProxy(settings.baseUrl, m);
    try {
      const { tests, failed, sample } = await runSuite(proxy.url);
      results.push({
        name: m.name,
        description: m.description,
        tests,
        failed,
        killed: m === CONTROL ? failed === 0 : failed > 0,
        sample,
      });
    } finally {
      await proxy.close();
    }
  }
  return results;
}

function markdown(results: Result[]): string {
  const lines = [
    '### Mutation control — the suite must fail on a misbehaving service',
    '',
    '| Mutation | What the proxy does | Tests | Failed | Verdict | First failing cases |',
    '|----------|--------------------|------:|-------:|---------|----------------------|',
  ];
  for (const r of results) {
    const verdict =
      r.name === CONTROL.name
        ? r.killed
          ? '🟢 green (control)'
          : '❌ CONTROL FAILED'
        : r.killed
          ? '✅ killed'
          : '❌ SURVIVED';
    lines.push(
      `| \`${r.name}\` | ${r.description} | ${r.tests} | ${r.failed} | ${verdict} | ${r.sample.join(', ') || '—'} |`,
    );
  }
  const mutants = results.filter((r) => r.name !== CONTROL.name);
  lines.push('', `**Mutation score: ${mutants.filter((r) => r.killed).length}/${mutants.length}**`);
  return lines.join('\n') + '\n';
}

const results = await run();
// the mutation runs go through the JSON reporter only: their coverage parts would leak into the next run
for (const f of readdirSync('reports')) if (/^api-coverage-\d+\.json$/.test(f)) rmSync(`reports/${f}`);
writeFileSync('reports/mutation.json', JSON.stringify(results, null, 2) + '\n');
writeFileSync('reports/mutation.md', markdown(results));
console.log(markdown(results));
process.exit(results.every((r) => r.killed) ? 0 : 1);
