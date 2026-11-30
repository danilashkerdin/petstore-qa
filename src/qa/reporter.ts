import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import type { FullConfig } from '@playwright/test';
import type { FullResult, Reporter, Suite, TestCase, TestResult } from 'playwright/types/testReporter';
import { coverageMarkdown, mergeCoverage, type CoverageReport } from './coverage.js';
import { IMAGE, runSeed, settings } from './config.js';
import { EXPECTED_SHA256, specBytes } from './contract/spec.js';
import { sha256Hex } from './contract/spec.js';

/** Writes the merged API coverage report and enforces ``PETSTORE_REQUIRE_API_COVERAGE=1`` (CI gate). */
/**
 * - merged API coverage report + ``PETSTORE_REQUIRE_API_COVERAGE=1`` enforcement (CI gate);
 *   the ``gate`` project owns ``reports/api-coverage.*``, any other project writes
 *   ``reports/api-coverage-<project>.*`` so a later isolated/nightly run never masks the gate's figure
 * - known defects (``known: [...]``) are shown as *skipped* in Allure instead of "passed"
 *   (allure-playwright maps expected failures to PASSED; we want them visible, see ADR-002)
 */
export default class QaReporter implements Reporter {
  private incomplete = false;
  private readonly expectedFailures = new Map<string, string>();
  /** projects of this run, decided in ``onBegin`` from the collected tests */
  private projects: string[] = [];

  onTestEnd(test: TestCase, result: TestResult): void {
    if (test.expectedStatus === 'failed' && result.status === 'failed') {
      const parent = test.parent.title;
      const describe = parent.replace(/ \[.*\]$/, '');
      const param = parent.match(/ \[(.*)\]$/)?.[1];
      const defects = test.tags.filter((t) => t.startsWith('@known-')).map((t) => t.slice('@known-'.length));
      this.expectedFailures.set(
        `${describe} · ${test.title}${param ? ` [${param}]` : ''}`,
        defects.join(', '),
      );
    }
  }

  onBegin(_config: FullConfig, suite: Suite): void {
    this.projects = [...new Set(suite.allTests().map((t) => t.parent.project()?.name ?? ''))]
      .filter(Boolean)
      .sort();
    // coverage parts of previous runs (e.g. the mutation check, which runs without this reporter)
    for (const f of existsSync('reports') ? readdirSync('reports') : [])
      if (/^api-coverage-\d+\.json$/.test(f)) rmSync(`reports/${f}`);
    const sha = sha256Hex(specBytes());
    console.log(
      `petstore: ${settings.baseUrl} · contract sha256 ${sha.slice(0, 12)}… (pin ${sha === EXPECTED_SHA256 ? 'ok' : 'MISMATCH'})`,
    );
    console.log(
      `run seed ${runSeed()} (reproduce with PETSTORE_RUN_SEED=${runSeed()}) · ${suite.allTests().length} tests`,
    );
    mkdirSync('allure-results', { recursive: true });
    writeFileSync(
      'allure-results/environment.properties',
      [
        `Image=${IMAGE}`,
        `Base\\ URL=${settings.baseUrl}`,
        `Contract\\ sha256=${sha}`,
        `Run\\ seed=${runSeed()}`,
        `Commit=${process.env.GITHUB_SHA ?? 'local'}`,
        `Run\\ ID=${process.env.GITHUB_RUN_ID ?? 'local'}`,
        `Node=${process.versions.node}`,
        `Playwright=${(process.versions as Record<string, string | undefined>).playwright ?? ''}`,
      ].join('\n') + '\n',
    );
  }

  onEnd(_result: FullResult): void {
    this.writeCoverage();
    this.markKnownDefects();
  }

  /** Merge the workers' coverage parts; a run that used the client nowhere leaves the reports alone. */
  private writeCoverage(): void {
    const parts: CoverageReport[] = [];
    for (const f of existsSync('reports') ? readdirSync('reports') : []) {
      if (/^api-coverage-\d+\.json$/.test(f)) {
        parts.push(JSON.parse(readFileSync(`reports/${f}`, 'utf8')) as CoverageReport);
        rmSync(`reports/${f}`);
      }
    }
    if (parts.length === 0) return;
    const report = mergeCoverage(parts);
    if (Object.keys(report.calls).length === 0) return;
    const gateOnly = this.projects.length === 1 && this.projects[0] === 'gate';
    const name = gateOnly ? 'api-coverage' : `api-coverage-${this.projects.join('+') || 'run'}`;
    writeFileSync(`reports/${name}.json`, JSON.stringify(report, null, 2) + '\n');
    writeFileSync(`reports/${name}.md`, coverageMarkdown(report));
    const line = `API coverage: ${report.covered}/${report.totalOperations} contract operations exercised (${report.percent.toFixed(0)} %) → reports/${name}.md`;
    console.log(`\n${'─'.repeat(60)}\n${line}`);
    if (report.uncovered.length) console.log(`  not exercised: ${report.uncovered.join(', ')}`);
    this.incomplete = process.env.PETSTORE_REQUIRE_API_COVERAGE === '1' && report.uncovered.length > 0;
    if (this.incomplete) console.log('  PETSTORE_REQUIRE_API_COVERAGE=1 → failing the run');
  }

  /** Rewrite Allure results of expected failures: status "skipped" + the defect reference. */
  private markKnownDefects(): void {
    if (this.expectedFailures.size === 0 || !existsSync('allure-results')) return;
    let marked = 0;
    for (const f of readdirSync('allure-results')) {
      if (!/-result\.json$/.test(f)) continue;
      const path = `allure-results/${f}`;
      const r = JSON.parse(readFileSync(path, 'utf8')) as {
        name: string;
        status: string;
        statusDetails?: Record<string, unknown>;
        labels?: { name: string; value: string }[];
      };
      const defects = this.expectedFailures.get(r.name);
      if (!defects || r.status !== 'passed') continue;
      r.status = 'skipped';
      r.statusDetails = {
        ...r.statusDetails,
        message: `Known defect (${defects}): the test checks the *correct* behaviour and fails until the defect is fixed.`,
      };
      r.labels = [...(r.labels ?? []), { name: 'known-defect', value: defects }];
      writeFileSync(path, JSON.stringify(r));
      marked++;
    }
    console.log(`known defects shown as skipped in Allure: ${marked}`);
  }

  async onExit(): Promise<void> {
    if (this.incomplete) process.exitCode = 1;
    await Promise.resolve(); // Reporter.onExit is async by contract
  }
}
