# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: nightly/poison/concurrency.spec.ts >> TC-PRF-001 >> Concurrent placeOrder with unique ids: every request is answered 2xx
- Location: src/qa/test.ts:159:7

# Error details

```
Error: 200 rounds; not answered with 200: placeOrder 5/4000

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 7

- Array []
+ Array [
+   "round 2 placeOrder: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 267c97be7f646d6d)\"}",
+   "round 2 placeOrder: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: c38f1dc01e89a672)\"}",
+   "round 2 placeOrder: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: a7d5b0045f5ea078)\"}",
+   "round 21 placeOrder: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 360916c2dd72b26d)\"}",
+   "round 21 placeOrder: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: e3fca217f8335313)\"}",
+ ]
```

# Test source

```ts
  1   | import * as allure from 'allure-js-commons';
  2   | import type { ApiResponse } from '../../../src/qa/client.js';
  3   | import { makeOrder, makePet } from '../../../src/qa/models.js';
  4   | import { cases, expect } from '../../../src/qa/test.js';
  5   | 
  6   | /**
  7   |  * Nightly on its own container: the bursts write ~2000 orders and ~1500 pets and may leave a store
  8   |  * unusable. Both races are probabilistic. Failure rates on GitHub-hosted runners are 3–7× lower than
  9   |  * locally (placeOrder 5/1000 vs 24–37; list reads 4/1500 vs 26–34), so the budgets are sized for CI:
  10  |  * with the observed CI rates a run without a single failure has a probability below 1e-4.
  11  |  */
  12  | const ORDER_ROUNDS = 200;
  13  | const ORDER_WIDTH = 20;
  14  | const PET_ROUNDS = 300;
  15  | const PET_READERS = 15;
  16  | const PET_WRITERS = 5;
  17  | const SEED_PET = 1;
  18  | 
  19  | const t = cases({
  20  |   level: 'Nightly',
  21  |   requirement: 'RQ-ORD-PLC',
  22  |   risks: ['R-25'],
  23  |   nightly: true,
  24  |   poison: true,
  25  | });
  26  | 
  27  | /** Run ``rounds`` bursts, count the answers per operation and list every answer that is not 200. */
  28  | async function measure(
  29  |   rounds: number,
  30  |   oneRound: () => Promise<readonly (readonly [string, ApiResponse])[]>,
  31  | ): Promise<{ summary: string; failed: string[] }> {
  32  |   const counts: Record<string, { ok: number; failed: number }> = {};
  33  |   const failed: string[] = [];
  34  |   for (let round = 1; round <= rounds; round++) {
  35  |     for (const [op, r] of await oneRound()) {
  36  |       const c = (counts[op] ??= { ok: 0, failed: 0 });
  37  |       c[r.status === 200 ? 'ok' : 'failed']++;
  38  |       if (r.status !== 200) failed.push(`round ${round} ${op}: ${r.status} ${r.body.slice(0, 120)}`);
  39  |     }
  40  |   }
  41  |   const summary = `${rounds} rounds; not answered with 200: ${Object.entries(counts)
  42  |     .map(([op, c]) => `${op} ${c.failed}/${c.ok + c.failed}`)
  43  |     .join(', ')}`;
  44  |   return { summary, failed };
  45  | }
  46  | 
  47  | t.testWith(
  48  |   'TC-PRF-001',
  49  |   'Concurrent placeOrder with unique ids: every request is answered 2xx',
  50  |   'P1',
  51  |   { known: ['DEF-035'] },
  52  |   async ({ api, ids }, testInfo) => {
  53  |     testInfo.setTimeout(180_000);
  54  |     const { summary, failed } = await measure(ORDER_ROUNDS, () =>
  55  |       Promise.all(
  56  |         Array.from({ length: ORDER_WIDTH }, () =>
  57  |           api.placeOrder(makeOrder(ids.next(), SEED_PET)).then((r) => ['placeOrder', r] as const),
  58  |         ),
  59  |       ),
  60  |     );
  61  |     await allure.attachment(
  62  |       'burst',
  63  |       [`${ORDER_WIDTH} parallel placeOrder per round · ${summary}`, ...failed].join('\n'),
  64  |       'text/plain',
  65  |     );
> 66  |     expect(failed, summary).toEqual([]);
      |                             ^ Error: 200 rounds; not answered with 200: placeOrder 5/4000
  67  |   },
  68  | );
  69  | 
  70  | t.testWith(
  71  |   'TC-PRF-002',
  72  |   'findByStatus / findByTags while pets are added: every request is answered 2xx',
  73  |   'P1',
  74  |   { requirement: 'RQ-PET-FBS', risks: ['R-26'], known: ['DEF-036'] },
  75  |   async ({ api, ids }, testInfo) => {
  76  |     testInfo.setTimeout(240_000);
  77  |     const { summary, failed } = await measure(PET_ROUNDS, () => {
  78  |       // the readers split between the two list operations: both iterate the store
  79  |       const reads = Array.from({ length: PET_READERS }, (_, i) =>
  80  |         i % 2 === 0
  81  |           ? api.findPetsByStatus('available').then((r) => ['findByStatus', r] as const)
  82  |           : api.findPetsByTags('tag1').then((r) => ['findByTags', r] as const),
  83  |       );
  84  |       const writes = Array.from({ length: PET_WRITERS }, () =>
  85  |         api.addPet(makePet(ids.next(), { name: 'race', photoUrls: [] })).then((r) => ['addPet', r] as const),
  86  |       );
  87  |       return Promise.all([...reads, ...writes]);
  88  |     });
  89  |     await allure.attachment(
  90  |       'burst',
  91  |       [
  92  |         `${PET_READERS} findByStatus / findByTags + ${PET_WRITERS} addPet in parallel per round · ${summary}`,
  93  |         ...failed,
  94  |       ].join('\n'),
  95  |       'text/plain',
  96  |     );
  97  |     expect(failed, summary).toEqual([]);
  98  |   },
  99  | );
  100 | 
```