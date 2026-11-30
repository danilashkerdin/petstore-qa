/**
 * GitHub step summary from Playwright JSON reports + API coverage markdown.
 *
 *   npx tsx scripts/ci-summary.ts reports/gate.json reports/isolated.json ... [--coverage reports/api-coverage.md]
 */
import { existsSync, readFileSync } from 'node:fs';
import { readJson } from '../src/qa/cli.js';

const args = process.argv.slice(2);
const coverageIndex = args.indexOf('--coverage');
const coveragePath = coverageIndex >= 0 ? args[coverageIndex + 1] : undefined;
const files = (coverageIndex >= 0 ? args.filter((_, i) => i < coverageIndex) : args).filter(existsSync);

interface Report {
  stats: { expected: number; unexpected: number; flaky: number; skipped: number; duration: number };
}

console.log('## Test run\n');
console.log('| Report | Expected | Unexpected | Flaky | Skipped | Time | |');
console.log('|--------|----------|------------|-------|---------|------|-|');
for (const f of files) {
  const r = readJson<Report>(f);
  const s = r.stats;
  console.log(
    `| \`${f}\` | ${s.expected} | ${s.unexpected} | ${s.flaky} | ${s.skipped} | ${(s.duration / 1000).toFixed(1)} s | ${s.unexpected ? '🔴' : '🟢'} |`,
  );
}
if (coveragePath && existsSync(coveragePath)) console.log('\n' + readFileSync(coveragePath, 'utf8'));
