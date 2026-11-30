import * as allure from 'allure-js-commons';
import { formatDiff, fuzzAgainstBaseline } from '../../src/qa/fuzz.js';
import { cases, expect } from '../../src/qa/test.js';

/**
 * Nightly (ADR-008): the fuzzer must find nothing that is not in fuzz/baseline.json.
 * Needs a throw-away container — the requests create pets, orders and users.
 */
const t = cases({ level: 'Nightly', requirement: 'RQ-ROB-5XX', risks: ['R-06', 'R-07'], nightly: true });

t.test('TC-FZZ-001', 'Fuzzing finds nothing new vs the baseline', 'P1', async ({}, testInfo) => {
  testInfo.setTimeout(180_000);
  const diff = await fuzzAgainstBaseline();
  await allure.attachment('fuzz diff', formatDiff(diff), 'text/plain');
  expect(diff.run.errors, 'fuzzer errors').toEqual([]);
  expect(diff.unannotated, 'baseline entries without a defect card or a note').toEqual([]);
  expect(diff.fresh, 'findings that are not in fuzz/baseline.json').toEqual([]);
});
