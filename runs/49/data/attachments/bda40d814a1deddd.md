# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: isolated/seed-destructive.spec.ts >> TC-SED-002 >> id "1" (string) must not be coerced to 1 and overwrite seed pet 1
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 400
Received: 200
```

# Test source

```ts
  1  | import { cases, expect } from '../../src/qa/test.js';
  2  | import type { PetstoreClient } from '../../src/qa/client.js';
  3  | 
  4  | /** Destructive to the seed records (pets 1–10, orders 1–3). Every case restores what it touched so the
  5  |  * cases stay independent of each other and of their execution order. */
  6  | const t = cases({
  7  |   level: 'L2',
  8  |   requirement: 'RQ-STATE-INT',
  9  |   risks: ['R-08'],
  10 |   destructive: true,
  11 |   known: ['DEF-009'],
  12 | });
  13 | 
  14 | const SEED_PET = 1;
  15 | const SEED_ORDER = 1;
  16 | 
  17 | const seedPet = async (api: PetstoreClient, cleanup: (fn: () => Promise<unknown>) => void) => {
  18 |   const pet = (await api.getPet(SEED_PET)).json();
  19 |   expect(pet.name).toBe('Cat 1');
  20 |   cleanup(() => api.updatePet(pet));
  21 |   return pet;
  22 | };
  23 | const seedOrder = async (api: PetstoreClient, cleanup: (fn: () => Promise<unknown>) => void) => {
  24 |   const order = (await api.getOrder(SEED_ORDER)).json<{ quantity: number }>();
  25 |   expect(order.quantity).toBe(100);
  26 |   cleanup(() => api.placeOrder(order));
  27 |   return order;
  28 | };
  29 | 
  30 | t.testWith(
  31 |   'TC-SED-001',
  32 |   'id 1.5 must not be truncated to 1 and overwrite seed pet 1',
  33 |   'P1',
  34 |   { negative: true },
  35 |   async ({ api, cleanup }) => {
  36 |     const pet = await seedPet(api, cleanup);
  37 |     const r = await api.addPet(`{"id": 1.5, "name": "FLOAT", "photoUrls": []}`);
  38 |     expect(r.status).toBe(400);
  39 |     expect((await api.getPet(SEED_PET)).json().name).toBe(pet.name);
  40 |   },
  41 | );
  42 | 
  43 | t.testWith(
  44 |   'TC-SED-002',
  45 |   'id "1" (string) must not be coerced to 1 and overwrite seed pet 1',
  46 |   'P1',
  47 |   { negative: true },
  48 |   async ({ api, cleanup }) => {
  49 |     const pet = await seedPet(api, cleanup);
  50 |     const r = await api.addPet('{"id": "1", "name": "STRID", "photoUrls": []}');
> 51 |     expect(r.status).toBe(400);
     |                      ^ Error: expect(received).toBe(expected) // Object.is equality
  52 |     expect((await api.getPet(SEED_PET)).json().name).toBe(pet.name);
  53 |   },
  54 | );
  55 | 
  56 | t.testWith(
  57 |   'TC-SED-003',
  58 |   'Deleting seed order 1 removes its quantity from inventory (I-1)',
  59 |   'P2',
  60 |   { requirement: 'RQ-INV-GET', risks: ['R-02'], known: [] },
  61 |   async ({ api, cleanup }) => {
  62 |     const order = await seedOrder(api, cleanup);
  63 |     const before = (await api.getInventory()).json<Record<string, number>>();
  64 |     expect((await api.deleteOrder(SEED_ORDER)).status).toBe(200);
  65 |     const after = (await api.getInventory()).json<Record<string, number>>();
  66 |     expect(after.placed ?? 0).toBe((before.placed ?? 0) - order.quantity);
  67 |   },
  68 | );
  69 | 
  70 | t.testWith(
  71 |   'TC-SED-004',
  72 |   'PUT on a seed pet is persisted',
  73 |   'P2',
  74 |   { requirement: 'RQ-PET-UPD', known: [] },
  75 |   async ({ api, cleanup, ids }) => {
  76 |     const pet = await seedPet(api, cleanup);
  77 |     const name = ids.name('seed-updated');
  78 |     expect((await api.updatePet({ ...pet, name })).status).toBe(200);
  79 |     expect((await api.getPet(SEED_PET)).json().name).toBe(name);
  80 |   },
  81 | );
  82 | 
  83 | t.testWith(
  84 |   'TC-SED-005',
  85 |   'findByTags on the seed data: tag1 → pets {1, 4, 7}',
  86 |   'P3',
  87 |   { requirement: 'RQ-PET-FBT', risks: ['R-14'], known: [] },
  88 |   async ({ api, cleanup }) => {
  89 |     await seedPet(api, cleanup);
  90 |     const found = (await api.findPetsByTags('tag1'))
  91 |       .json<{ id: number }[]>()
  92 |       .map((p) => p.id)
  93 |       .sort();
  94 |     expect(found).toEqual([1, 4, 7]);
  95 |   },
  96 | );
  97 | 
```