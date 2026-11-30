# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: isolated/inventory-poison.spec.ts >> TC-PSN-007 >> Order with a non-enum status adds no junk inventory keys
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toContain(expected) // indexOf

Expected value: "zzz"
Received array: ["placed", "approved", "delivered"]
```

# Test source

```ts
  1  | import { ORDER_STATUSES } from '../../src/qa/models.js';
  2  | import { cases, expect } from '../../src/qa/test.js';
  3  | import type { PetstoreClient } from '../../src/qa/client.js';
  4  | 
  5  | /** Poison: orders with a missing (DEF-004) or non-enum (DEF-007) ``status`` break or pollute inventory.
  6  |  * Each case deletes the offending order so the container stays usable for the remaining ones. */
  7  | const t = cases({ level: 'L2', requirement: 'RQ-STATE-INT', risks: ['R-02'], poison: true });
  8  | 
  9  | const inventory = (api: PetstoreClient) => api.getInventory();
  10 | 
  11 | t.testWith(
  12 |   'TC-PSN-006',
  13 |   'Order without status keeps inventory available',
  14 |   'P0',
  15 |   { negative: true, known: ['DEF-004'] },
  16 |   async ({ api, ids }) => {
  17 |     const id = ids.next();
  18 |     try {
  19 |       await api.placeOrder({ id, petId: 1, quantity: 1 });
  20 |       expect((await inventory(api)).status).toBe(200);
  21 |     } finally {
  22 |       await api.deleteOrder(id);
  23 |     }
  24 |     expect((await inventory(api)).status).toBe(200);
  25 |   },
  26 | );
  27 | 
  28 | t.testWith(
  29 |   'TC-PSN-007',
  30 |   'Order with a non-enum status adds no junk inventory keys',
  31 |   'P1',
  32 |   { negative: true, known: ['DEF-007'] },
  33 |   async ({ api, ids }) => {
  34 |     const id = ids.next();
  35 |     try {
  36 |       await api.placeOrder({ id, petId: 1, quantity: 1, status: 'zzz' });
  37 |       for (const key of Object.keys((await inventory(api)).json()))
> 38 |         expect([...ORDER_STATUSES]).toContain(key);
     |                                     ^ Error: expect(received).toContain(expected) // indexOf
  39 |     } finally {
  40 |       await api.deleteOrder(id);
  41 |     }
  42 |   },
  43 | );
  44 | 
  45 | t.testWith(
  46 |   'TC-PSN-014',
  47 |   'Order with a non-enum status → 405 Invalid input',
  48 |   'P1',
  49 |   { negative: true, requirement: 'RQ-ORD-PLC', risks: ['R-02', 'R-06'], known: ['DEF-007'] },
  50 |   async ({ api, ids }) => {
  51 |     const id = ids.next();
  52 |     try {
  53 |       const r = await api.placeOrder({ id, petId: 1, quantity: 1, status: 'zzz' });
  54 |       expect([400, 405]).toContain(r.status);
  55 |     } finally {
  56 |       await api.deleteOrder(id);
  57 |     }
  58 |   },
  59 | );
  60 | 
  61 | t.test('TC-PSN-015', 'On a clean container the inventory keys are within the enum', 'P2', async ({ api }) => {
  62 |   for (const key of Object.keys((await inventory(api)).json())) expect([...ORDER_STATUSES]).toContain(key);
  63 | });
  64 | 
```