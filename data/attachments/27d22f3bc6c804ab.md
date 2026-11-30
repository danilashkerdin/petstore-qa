# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: isolated/user-store-poison.spec.ts >> TC-PSN-002 >> Nameless user must not break other users (no cascade)
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 200
Received: 500
```

# Test source

```ts
  1  | import { makeUser } from '../../src/qa/models.js';
  2  | import { cases, expect } from '../../src/qa/test.js';
  3  | import type { PetstoreClient } from '../../src/qa/client.js';
  4  | 
  5  | /** Poison (DEF-001, blocker): a user without ``username`` must be rejected and must not break the user
  6  |  * store. If accepted, every ``/user/*`` operation answers 500 until the container restarts — hence
  7  |  * these cases run only on a throw-away container. */
  8  | const t = cases({
  9  |   level: 'L2',
  10 |   requirement: 'RQ-STATE-INT',
  11 |   risks: ['R-01'],
  12 |   poison: true,
  13 |   known: ['DEF-001'],
  14 | });
  15 | 
  16 | const storeWorks = async (api: PetstoreClient, username: string): Promise<void> => {
  17 |   expect((await api.getUser(username)).status).toBe(200);
  18 | };
  19 | 
  20 | t.testWith(
  21 |   'TC-PSN-002',
  22 |   'Nameless user must not break other users (no cascade)',
  23 |   'P0',
  24 |   {},
  25 |   async ({ api, user }) => {
  26 |     await api.createUser({ id: 2, firstName: 'NoUsername' });
  27 |     await storeWorks(api, user.username);
> 28 |     expect((await api.createUser(makeUser('qa_after_poison'))).status).toBe(200);
     |                                                                        ^ Error: expect(received).toBe(expected) // Object.is equality
  29 |     expect((await api.getUser('qa_after_poison')).status).toBe(200);
  30 |   },
  31 | );
  32 | 
  33 | t.testWith(
  34 |   'TC-PSN-001',
  35 |   'createUser without username is rejected (4xx)',
  36 |   'P0',
  37 |   { negative: true },
  38 |   async ({ api }) => {
  39 |     const r = await api.createUser({ id: 1, firstName: 'NoUsername' });
  40 |     expect(r.status).toBeGreaterThanOrEqual(400);
  41 |     expect(r.status).toBeLessThan(500);
  42 |   },
  43 | );
  44 | 
  45 | t.testWith(
  46 |   'TC-PSN-003',
  47 |   'createWithList with an element without username is rejected',
  48 |   'P0',
  49 |   { negative: true },
  50 |   async ({ api }) => {
  51 |     const r = await api.createUsersWithList([{ id: 3, firstName: 'X' }]);
  52 |     expect(r.status).toBeGreaterThanOrEqual(400);
  53 |     expect(r.status).toBeLessThan(500);
  54 |   },
  55 | );
  56 | 
  57 | t.testWith(
  58 |   'TC-PSN-004',
  59 |   'updateUser with a body without username is rejected',
  60 |   'P0',
  61 |   { negative: true },
  62 |   async ({ api, user }) => {
  63 |     const r = await api.updateUser(user.username, { id: user.id, firstName: 'NoUsername' });
  64 |     expect(r.status).toBeGreaterThanOrEqual(400);
  65 |     expect(r.status).toBeLessThan(500);
  66 |   },
  67 | );
  68 | 
  69 | t.testWith(
  70 |   'TC-PSN-005',
  71 |   'username: null is rejected like a missing username',
  72 |   'P0',
  73 |   { negative: true },
  74 |   async ({ api }) => {
  75 |     const r = await api.createUser({ id: 4, username: null, firstName: 'Null' });
  76 |     expect(r.status).toBeGreaterThanOrEqual(400);
  77 |     expect(r.status).toBeLessThan(500);
  78 |   },
  79 | );
  80 | 
```