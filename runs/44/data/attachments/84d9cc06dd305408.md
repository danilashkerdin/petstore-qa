# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: security/authorization.spec.ts >> TC-SEC-AUTHZ-006 >> DELETE /user/{name} without a session → 401/403, user stays
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toContain(expected) // indexOf

Expected value: 200
Received array: [401, 403]
```

# Test source

```ts
  1  | import { makePet } from '../../src/qa/models.js';
  2  | import { cases, expect } from '../../src/qa/test.js';
  3  | 
  4  | /** Contract: pet operations require ``petstore_auth``, inventory requires ``api_key``, user management
  5  |  * is "only for the logged in user". Without valid credentials such calls must be rejected with 401/403
  6  |  * and must not change state. */
  7  | const t = cases({
  8  |   level: 'L2',
  9  |   requirement: 'RQ-SEC-AUTHZ',
  10 |   risks: ['R-04'],
  11 |   security: true,
  12 |   known: ['DEF-003'],
  13 | });
  14 | 
  15 | const UNAUTHORIZED = [401, 403];
  16 | const GARBAGE_BEARER = { Authorization: 'Bearer eyJhbGciOiJIUzI1NiJ9.garbage.signature' };
  17 | const GARBAGE_KEY = { api_key: 'not-a-real-key' };
  18 | 
  19 | t.test('TC-SEC-AUTHZ-001', 'getPetById without credentials → 401/403', 'P0', async ({ api, pet }) => {
  20 |   expect(UNAUTHORIZED).toContain((await api.getPet(pet.id!)).status);
  21 | });
  22 | 
  23 | t.test(
  24 |   'TC-SEC-AUTHZ-002',
  25 |   'addPet without OAuth token → 401/403 and nothing is created',
  26 |   'P0',
  27 |   async ({ api, ids, cleanup }) => {
  28 |     const id = ids.next();
  29 |     cleanup(() => api.deletePet(id));
  30 |     const r = await api.addPet(makePet(id, { name: 'unauthorized' }));
  31 |     expect(UNAUTHORIZED).toContain(r.status);
  32 |     expect((await api.getPet(id)).status).toBe(404);
  33 |   },
  34 | );
  35 | 
  36 | t.test('TC-SEC-AUTHZ-003', 'getInventory without api_key → 401/403', 'P0', async ({ api }) => {
  37 |   expect(UNAUTHORIZED).toContain((await api.getInventory()).status);
  38 | });
  39 | 
  40 | t.test('TC-SEC-AUTHZ-004', 'getInventory with an invalid api_key → 401/403', 'P0', async ({ api }) => {
  41 |   expect(UNAUTHORIZED).toContain((await api.getInventory({ headers: GARBAGE_KEY })).status);
  42 | });
  43 | 
  44 | t.test(
  45 |   'TC-SEC-AUTHZ-005',
  46 |   'createUser without a logged-in session → 401/403',
  47 |   'P0',
  48 |   async ({ api, ids, cleanup }) => {
  49 |     const username = ids.username();
  50 |     cleanup(() => api.deleteUser(username));
  51 |     const r = await api.createUser({ username });
  52 |     expect(UNAUTHORIZED).toContain(r.status);
  53 |     expect((await api.getUser(username)).status).toBe(404);
  54 |   },
  55 | );
  56 | 
  57 | t.test(
  58 |   'TC-SEC-AUTHZ-006',
  59 |   'DELETE /user/{name} without a session → 401/403, user stays',
  60 |   'P0',
  61 |   async ({ api, user }) => {
> 62 |     expect(UNAUTHORIZED).toContain((await api.deleteUser(user.username)).status);
     |                          ^ Error: expect(received).toContain(expected) // indexOf
  63 |     expect((await api.getUser(user.username)).status).toBe(200);
  64 |   },
  65 | );
  66 | 
  67 | t.test(
  68 |   'TC-SEC-AUTHZ-007',
  69 |   'A garbage Bearer token is rejected like no token',
  70 |   'P0',
  71 |   async ({ api, ids, cleanup }) => {
  72 |     const id = ids.next();
  73 |     cleanup(() => api.deletePet(id));
  74 |     expect(UNAUTHORIZED).toContain(
  75 |       (await api.addPet(makePet(id, { name: 'garbage-token' }), { headers: GARBAGE_BEARER })).status,
  76 |     );
  77 |   },
  78 | );
  79 | 
```