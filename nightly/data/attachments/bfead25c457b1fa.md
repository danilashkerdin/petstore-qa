# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: nightly/poison/concurrency.spec.ts >> TC-PRF-002 >> findByStatus / findByTags while pets are added: every request is answered 2xx
- Location: src/qa/test.ts:159:7

# Error details

```
Error: 300 rounds; not answered with 200: findByStatus 19/2400, findByTags 10/2100, addPet 0/1500

expect(received).toEqual(expected) // deep equality

- Expected  -  1
+ Received  + 31

- Array []
+ Array [
+   "round 15 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: c92454ae45dc07c5)\"}",
+   "round 16 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 03f9a4cc572fa412)\"}",
+   "round 23 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 4e9bfc5125680720)\"}",
+   "round 99 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: bba0c2ae244ed723)\"}",
+   "round 106 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: b39aa69c216e0137)\"}",
+   "round 136 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 837499b8e8724b50)\"}",
+   "round 140 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 88783b6ff6719bc9)\"}",
+   "round 157 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: bc6b0387d2ef9fab)\"}",
+   "round 182 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 804c8546d362e5fa)\"}",
+   "round 190 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ee36491253360f7a)\"}",
+   "round 193 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 70ac578d773fe99a)\"}",
+   "round 193 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 2f77578d6db9a005)\"}",
+   "round 197 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 8fb41776d0bc206d)\"}",
+   "round 209 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 69fa77f72c13f3c3)\"}",
+   "round 214 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 0dbb7e8d01a6cade)\"}",
+   "round 219 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 84917714627f49fe)\"}",
+   "round 222 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 4ccd4f74ec3664d8)\"}",
+   "round 226 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 31f2c5dbe7133eb4)\"}",
+   "round 238 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 9ebfa62ff9b8be87)\"}",
+   "round 261 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 2d67de1d601e15e7)\"}",
+   "round 261 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 20e97f3f5881555d)\"}",
+   "round 265 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 14cff12c99fb3687)\"}",
+   "round 275 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 528f57710acd05c4)\"}",
+   "round 278 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: a1f88fe6fc6e479d)\"}",
+   "round 279 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: c301dd80159724a5)\"}",
+   "round 280 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 1f9cb8316286dd12)\"}",
+   "round 288 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 499e92990d4bab15)\"}",
+   "round 297 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ee5c4833e53f95f1)\"}",
+   "round 299 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ad2b176b916c134b)\"}",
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
  66  |     expect(failed, summary).toEqual([]);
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
> 97  |     expect(failed, summary).toEqual([]);
      |                             ^ Error: 300 rounds; not answered with 200: findByStatus 19/2400, findByTags 10/2100, addPet 0/1500
  98  |   },
  99  | );
  100 | 
```