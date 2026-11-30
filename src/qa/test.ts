import { test as base, expect } from './fixtures.js';
import * as allure from 'allure-js-commons';
import { settings } from './config.js';
import { defect, issueUrl } from './defects.js';
import { requirements, riskIds } from './traceability.js';

export type Level = 'L0' | 'L1' | 'L2' | 'L3' | 'Nightly';
export type Priority = 'P0' | 'P1' | 'P2' | 'P3';

export interface CaseOptions {
  /** parameter label for parametrised cases (``TC-CON-010 [getPetById:xml]``) */
  param?: string;
  /** requirement id; defaults to the module-level ``cases({ requirement })`` */
  requirement?: string;
  /** risk ids; defaults to the module-level ``cases({ risks })`` */
  /** risk ids; ``[]`` overrides the module default */
  risks?: string[];
  /** defect cards this case documents (shown as Allure links; the test is *not* expected to fail) */
  defects?: string[];
  /** open defect cards that make this case fail → expected-to-fail (strict: a pass fails the run) */
  known?: string[];
  negative?: boolean;
  security?: boolean;
  /** leaves state that breaks other tests → ``isolated`` project only */
  poison?: boolean;
  /** mutates seed records → ``isolated`` project only */
  destructive?: boolean;
  /** long-running → excluded from the gate */
  nightly?: boolean;
}

type TestBody = Parameters<typeof base>[2];

const ID_RE = /^TC-[A-Z0-9]+(-[A-Z0-9]+)*-\d{3}$/;
const PRIORITIES: Priority[] = ['P0', 'P1', 'P2', 'P3'];
const SEVERITY: Record<Priority, string> = { P0: 'blocker', P1: 'critical', P2: 'normal', P3: 'minor' };
const LEVEL_NAME: Record<Level, string> = {
  L0: 'L0 Smoke',
  L1: 'L1 Contract',
  L2: 'L2 Functional',
  L3: 'L3 Integration',
  Nightly: 'Nightly',
};
const AREA: Record<string, string> = {
  l0_smoke: 'Smoke',
  l1_contract: 'Contract',
  l3_integration: 'Integration',
  security: 'Security',
  isolated: 'Isolated',
  nightly: 'Nightly',
  pet: 'Pet',
  store: 'Store',
  user: 'User',
};

/** Spec file of the ``cases()`` caller (``testInfo.file`` points to this wrapper, not to the spec). */
function callerSpecFile(): string {
  for (const line of (new Error().stack ?? '').split('\n')) {
    const m = line.match(/(?:file:\/\/)?(\/?[^()\s]+\.spec\.ts):\d+:\d+/);
    if (m?.[1]) return m[1];
  }
  return '';
}

/** Area (Allure suite) from the test file path: ``tests/l2_functional/pet/x.spec.ts`` → ``Pet``. */
export function areaOf(file: string): string {
  const parts = file.split(/[\\/]/);
  const i = parts.lastIndexOf('tests');
  const top = parts[i + 1] ?? '';
  return AREA[top] ?? AREA[parts[i + 2] ?? ''] ?? 'Other';
}

function validate(
  id: string,
  priority: Priority,
  requirement: string,
  risks: string[],
  known: string[],
  defects: string[],
): void {
  if (!ID_RE.test(id)) throw new Error(`${id} is not a valid case id (expected like TC-PET-ADD-001)`);
  if (!PRIORITIES.includes(priority))
    throw new Error(`${id}: priority must be one of ${PRIORITIES.join(', ')}`);
  if (!requirements().has(requirement)) throw new Error(`${id}: unknown requirement ${requirement}`);
  const riskSet = new Set(riskIds());
  for (const r of risks)
    if (!riskSet.has(r)) throw new Error(`${id}: unknown risk ${r} (not in docs/03-risk-assessment.md)`);
  for (const d of [...known, ...defects]) {
    const card = defect(d);
    if (!card) throw new Error(`${id}: defect card ${d} not found in docs/defects`);
    if (known.includes(d) && !['open', 'in-progress'].includes(card.status))
      throw new Error(`${id}: known defect ${d} has status '${card.status}'`);
  }
}

/** Module-level defaults; every option can be overridden per case. */
export type CaseDefaults = { level: Level } & Pick<
  CaseOptions,
  | 'requirement'
  | 'risks'
  | 'defects'
  | 'known'
  | 'negative'
  | 'security'
  | 'poison'
  | 'destructive'
  | 'nightly'
>;

/** Test factory bound to a module: ``const t = cases({ level: 'L2', requirement: 'RQ-PET-GET', risks: ['R-15'] })``. */
export function cases(defaults: CaseDefaults) {
  const specFile = callerSpecFile();
  const register = (id: string, title: string, priority: Priority, o: CaseOptions, fn: TestBody) => {
    const requirement = o.requirement ?? defaults.requirement;
    if (!requirement)
      throw new Error(`${id}: no requirement — pass it in cases({...}) or in the case options`);
    // per-case options override the module defaults (an explicit ``known: []`` opts out)
    const known = o.known ?? defaults.known ?? [];
    const defects = o.defects ?? defaults.defects ?? [];
    const meta = {
      level: defaults.level,
      priority,
      requirement,
      risks: o.risks ?? defaults.risks ?? [],
      defects,
      known,
      negative: o.negative === true || defaults.negative === true,
      security: o.security === true || defaults.security === true,
      poison: o.poison === true || defaults.poison === true,
      destructive: o.destructive === true || defaults.destructive === true,
      nightly: o.nightly === true || defaults.nightly === true,
    };
    validate(id, priority, meta.requirement, meta.risks, meta.known, meta.defects);
    const tags = [
      `@${meta.level}`,
      `@${meta.priority}`,
      `@${meta.requirement}`,
      ...meta.risks.map((r) => `@${r}`),
      ...(meta.negative ? ['@negative'] : []),
      ...(meta.security ? ['@security'] : []),
      ...(meta.poison ? ['@poison'] : []),
      ...(meta.destructive ? ['@destructive'] : []),
      ...(meta.nightly ? ['@nightly'] : []),
      ...meta.defects.map((d) => `@${d}`),
      ...meta.known.map((d) => `@known-${d}`),
    ];
    // Playwright resolves fixtures from the callback's destructuring pattern, so the user's
    // callback is registered as-is; metadata/expected-failure live in the surrounding describe.
    const describeTitle = o.param ? `${id} [${o.param}]` : id;
    base.describe(describeTitle, () => {
      base.beforeEach(async ({}, testInfo) => {
        const github = `https://github.com/${settings.githubRepo}`;
        allure.displayName(`${id} · ${title}${o.param ? ` [${o.param}]` : ''}`);
        allure.parentSuite(LEVEL_NAME[meta.level]);
        allure.suite(areaOf(specFile));
        allure.subSuite(
          specFile
            .split(/[\\/]/)
            .pop()!
            .replace(/\.spec\.ts$/, ''),
        );
        allure.severity(SEVERITY[priority]);
        allure.label('tc', id);
        allure.label('layer', LEVEL_NAME[meta.level]);
        allure.label('requirement', meta.requirement);
        allure.label('zone', requirements().get(meta.requirement)?.zone ?? '');
        for (const r of meta.risks) allure.label('risk', r);
        for (const d of meta.defects) allure.link(issueUrl(defect(d)!, github), d, 'issue');
        for (const c of meta.known.map((d) => defect(d)!)) allure.link(issueUrl(c, github), c.id, 'issue');
        testInfo.annotations.push(
          { type: 'tc', description: id },
          { type: 'requirement', description: meta.requirement },
        );
      });
      if (meta.known.length > 0)
        base.fail(true, meta.known.map((d) => `${d}: ${defect(d)!.title}`).join('; '));
      base(title, { tag: tags }, fn);
    });
  };
  return {
    test: (id: string, title: string, priority: Priority, fn: TestBody) =>
      register(id, title, priority, {}, fn),
    testWith: (id: string, title: string, priority: Priority, o: CaseOptions, fn: TestBody) =>
      register(id, title, priority, o, fn),
  };
}

export { base as test, expect, allure };
