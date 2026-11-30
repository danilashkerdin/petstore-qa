/**
 * Property-based fuzzing of the frozen contract against the live service, diffed against
 * fuzz/baseline.json (``src/qa/fuzz.ts``). Run on a throw-away container: the requests mutate state.
 *
 *   npx tsx scripts/fuzz.ts                      # exit 1 on new findings (or unannotated baseline entries)
 *   npx tsx scripts/fuzz.ts --update-baseline    # rewrite the baseline (annotate new entries!)
 *   npx tsx scripts/fuzz.ts --runs 100 --seed 7
 *
 * Exit codes: 0 clean · 1 new/unannotated findings · 2 the fuzzer itself failed.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import {
  BASELINE_PATH,
  findingKey,
  formatDiff,
  fuzzAgainstBaseline,
  loadBaseline,
  type Baseline,
  type BaselineEntry,
  type CheckName,
} from '../src/qa/fuzz.js';

const arg = (name: string, fallback: string): string => {
  const i = process.argv.indexOf(name);
  return i >= 0 ? (process.argv[i + 1] ?? fallback) : fallback;
};

const baseline = loadBaseline();
const diff = await fuzzAgainstBaseline({
  runs: Number(arg('--runs', String(baseline.runs))),
  seed: Number(arg('--seed', String(baseline.seed))),
}).catch((error: unknown) => {
  console.error(`fuzz aborted: ${error instanceof Error ? error.message : 'unknown error'}`);
  process.exit(2);
});

mkdirSync('reports', { recursive: true });
writeFileSync(
  'reports/fuzz.json',
  JSON.stringify(
    {
      examples: diff.run.examples,
      seed: diff.run.seed,
      errors: diff.run.errors,
      findings: Object.fromEntries(diff.run.findings),
    },
    null,
    2,
  ) + '\n',
);
console.log(formatDiff(diff));

if (process.argv.includes('--update-baseline')) {
  const runs = Number(arg('--runs', String(diff.baseline.runs)));
  const previous = new Map(diff.baseline.findings.map((e) => [findingKey(e), e]));
  const findings: BaselineEntry[] = [...diff.run.findings.keys()].sort().map((key) => {
    const [check, operation] = split(key);
    const prev = previous.get(key);
    return { check, operation, defects: prev?.defects ?? [], note: prev?.note ?? 'TODO annotate' };
  });
  const next: Baseline = { ...diff.baseline, seed: diff.run.seed, runs, findings };
  writeFileSync(BASELINE_PATH, JSON.stringify(next, null, 2) + '\n');
  console.log(`baseline rewritten: ${findings.length} entries — annotate 'TODO annotate' entries`);
  process.exit(0);
}
process.exit(diff.run.errors.length ? 2 : diff.fresh.length || diff.unannotated.length ? 1 : 0);

/** ``ST101 server error|GET /pet`` → ``['ST101 server error', 'GET /pet']``. */
function split(key: string): [CheckName, string] {
  const i = key.indexOf('|');
  return [key.slice(0, i) as CheckName, key.slice(i + 1)];
}
