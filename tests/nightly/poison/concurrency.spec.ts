import * as allure from 'allure-js-commons';
import type { ApiResponse } from '../../../src/qa/client.js';
import { makeOrder, makePet } from '../../../src/qa/models.js';
import { cases, expect } from '../../../src/qa/test.js';

/**
 * Nightly on its own container: the bursts write ~2000 orders and ~1500 pets and may leave a store
 * unusable. Both races are probabilistic. Failure rates on GitHub-hosted runners are 3–7× lower than
 * locally (placeOrder 5/1000 vs 24–37; list reads 4/1500 vs 26–34), so the budgets are sized for CI:
 * with the observed CI rates a run without a single failure has a probability below 1e-4.
 */
const ORDER_ROUNDS = 200;
const ORDER_WIDTH = 20;
const PET_ROUNDS = 300;
const PET_READERS = 15;
const PET_WRITERS = 5;
const SEED_PET = 1;

const t = cases({
  level: 'Nightly',
  requirement: 'RQ-ORD-PLC',
  risks: ['R-25'],
  nightly: true,
  poison: true,
});

/** Run ``rounds`` bursts, count the answers per operation and list every answer that is not 200. */
async function measure(
  rounds: number,
  oneRound: () => Promise<readonly (readonly [string, ApiResponse])[]>,
): Promise<{ summary: string; failed: string[] }> {
  const counts: Record<string, { ok: number; failed: number }> = {};
  const failed: string[] = [];
  for (let round = 1; round <= rounds; round++) {
    for (const [op, r] of await oneRound()) {
      const c = (counts[op] ??= { ok: 0, failed: 0 });
      c[r.status === 200 ? 'ok' : 'failed']++;
      if (r.status !== 200) failed.push(`round ${round} ${op}: ${r.status} ${r.body.slice(0, 120)}`);
    }
  }
  const summary = `${rounds} rounds; not answered with 200: ${Object.entries(counts)
    .map(([op, c]) => `${op} ${c.failed}/${c.ok + c.failed}`)
    .join(', ')}`;
  return { summary, failed };
}

t.testWith(
  'TC-PRF-001',
  'Concurrent placeOrder with unique ids: every request is answered 2xx',
  'P1',
  { known: ['DEF-035'] },
  async ({ api, ids }, testInfo) => {
    testInfo.setTimeout(180_000);
    const { summary, failed } = await measure(ORDER_ROUNDS, () =>
      Promise.all(
        Array.from({ length: ORDER_WIDTH }, () =>
          api.placeOrder(makeOrder(ids.next(), SEED_PET)).then((r) => ['placeOrder', r] as const),
        ),
      ),
    );
    await allure.attachment(
      'burst',
      [`${ORDER_WIDTH} parallel placeOrder per round · ${summary}`, ...failed].join('\n'),
      'text/plain',
    );
    expect(failed, summary).toEqual([]);
  },
);

t.testWith(
  'TC-PRF-002',
  'findByStatus / findByTags while pets are added: every request is answered 2xx',
  'P1',
  { requirement: 'RQ-PET-FBS', risks: ['R-26'], known: ['DEF-036'] },
  async ({ api, ids }, testInfo) => {
    testInfo.setTimeout(240_000);
    const { summary, failed } = await measure(PET_ROUNDS, () => {
      // the readers split between the two list operations: both iterate the store
      const reads = Array.from({ length: PET_READERS }, (_, i) =>
        i % 2 === 0
          ? api.findPetsByStatus('available').then((r) => ['findByStatus', r] as const)
          : api.findPetsByTags('tag1').then((r) => ['findByTags', r] as const),
      );
      const writes = Array.from({ length: PET_WRITERS }, () =>
        api.addPet(makePet(ids.next(), { name: 'race', photoUrls: [] })).then((r) => ['addPet', r] as const),
      );
      return Promise.all([...reads, ...writes]);
    });
    await allure.attachment(
      'burst',
      [
        `${PET_READERS} findByStatus / findByTags + ${PET_WRITERS} addPet in parallel per round · ${summary}`,
        ...failed,
      ].join('\n'),
      'text/plain',
    );
    expect(failed, summary).toEqual([]);
  },
);
