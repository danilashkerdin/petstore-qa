# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: nightly/poison/concurrency.spec.ts >> TC-PRF-002 >> findByStatus / findByTags while pets are added: every request is answered 2xx
- Location: src/qa/test.ts:159:7

# Error details

```
Error: 300 rounds; not answered with 200: findByStatus 19/2400, findByTags 8/2100, addPet 0/1500

expect(received).toEqual(expected) // deep equality

- Expected  -  1
+ Received  + 29

- Array []
+ Array [
+   "round 6 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: d19c9e031e06b546)\"}",
+   "round 32 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ab49eb3ebe08eff3)\"}",
+   "round 39 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 50a8718dc7ddb430)\"}",
+   "round 52 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 2e72525f24794cd6)\"}",
+   "round 80 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 6e785594fe6f21ad)\"}",
+   "round 141 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 2de82eaa27e4d082)\"}",
+   "round 142 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 144d6fc3a1c213db)\"}",
+   "round 156 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 3224284e04005bb9)\"}",
+   "round 162 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ea27139ccba42ee5)\"}",
+   "round 166 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 26c711e511368548)\"}",
+   "round 175 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 0349b4e7512bc00a)\"}",
+   "round 177 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 1b62985b99456752)\"}",
+   "round 178 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 4fce836b75e26d65)\"}",
+   "round 183 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 4fab04660949a309)\"}",
+   "round 185 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ad5330d2ee8b9600)\"}",
+   "round 190 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: fbbff0b09254660c)\"}",
+   "round 196 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 6d6a53622f7e7b3f)\"}",
+   "round 203 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 0302cce6e76278b5)\"}",
+   "round 203 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 3a29419364fb074d)\"}",
+   "round 234 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 536be848266659ac)\"}",
+   "round 244 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 6a541a2c5bfab705)\"}",
+   "round 245 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 59638c3bea5c970f)\"}",
+   "round 259 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: b40c8088bb62e65b)\"}",
+   "round 262 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: ffc733f1b0dbe935)\"}",
+   "round 270 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 87ac79995157fb13)\"}",
+   "round 286 findByTags: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 4837624a7bb81877)\"}",
+   "round 291 findByStatus: 500 {\"code\":500,\"message\":\"There was an error processing your request. It has been logged (ID: 7235b93d4fc190f5)\"}",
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
      |                             ^ Error: 300 rounds; not answered with 200: findByStatus 19/2400, findByTags 8/2100, addPet 0/1500
  98  |   },
  99  | );
  100 | 
```