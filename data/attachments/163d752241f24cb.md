# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: isolated/pet-poison.spec.ts >> TC-PSN-010 >> addPet with a status outside the enum is rejected with 405
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 405
Received: 200
```

# Test source

```ts
  1  | import { makePet } from '../../src/qa/models.js';
  2  | import { cases, expect } from '../../src/qa/test.js';
  3  | 
  4  | /** Poison: pets with missing required fields (DEF-005) or a non-enum status (DEF-006) persist as broken records. */
  5  | const t = cases({
  6  |   level: 'L2',
  7  |   requirement: 'RQ-PET-ADD',
  8  |   risks: ['R-06'],
  9  |   poison: true,
  10 |   known: ['DEF-005'],
  11 | });
  12 | 
  13 | t.testWith(
  14 |   'TC-PSN-008',
  15 |   'addPet without name (required) is rejected with 405',
  16 |   'P1',
  17 |   { negative: true },
  18 |   async ({ api, ids, cleanup }) => {
  19 |     const id = ids.next();
  20 |     cleanup(() => api.deletePet(id));
  21 |     expect((await api.addPet({ id, photoUrls: [] })).status).toBe(405);
  22 |   },
  23 | );
  24 | 
  25 | t.testWith(
  26 |   'TC-PSN-009',
  27 |   'addPet without photoUrls (required) is rejected with 405',
  28 |   'P1',
  29 |   { negative: true },
  30 |   async ({ api, ids, cleanup }) => {
  31 |     const id = ids.next();
  32 |     cleanup(() => api.deletePet(id));
  33 |     expect((await api.addPet({ id, name: 'no-photos' })).status).toBe(405);
  34 |   },
  35 | );
  36 | 
  37 | t.testWith(
  38 |   'TC-PSN-010',
  39 |   'addPet with a status outside the enum is rejected with 405',
  40 |   'P1',
  41 |   { negative: true, known: ['DEF-006'] },
  42 |   async ({ api, ids, cleanup }) => {
  43 |     const id = ids.next();
  44 |     cleanup(() => api.deletePet(id));
> 45 |     expect((await api.addPet(makePet(id, { status: 'bogus' }))).status).toBe(405);
     |                                                                         ^ Error: expect(received).toBe(expected) // Object.is equality
  46 |   },
  47 | );
  48 | 
  49 | t.testWith(
  50 |   'TC-PSN-011',
  51 |   'updatePet without name is rejected and keeps the stored name',
  52 |   'P1',
  53 |   { negative: true, requirement: 'RQ-PET-UPD', risks: ['R-05', 'R-06'] },
  54 |   async ({ api, pet }) => {
  55 |     const { id, ...body } = pet;
  56 |     const r = await api.updatePet(body);
  57 |     expect([400, 405]).toContain(r.status);
  58 |     expect((await api.getPet(id!)).json().name).toBe(pet.name);
  59 |   },
  60 | );
  61 | 
  62 | t.testWith(
  63 |   'TC-PSN-012',
  64 |   'updatePet with a status outside the enum is rejected',
  65 |   'P1',
  66 |   { negative: true, requirement: 'RQ-PET-UPD', risks: ['R-06'], known: ['DEF-006'] },
  67 |   async ({ api, pet }) => {
  68 |     expect([400, 405]).toContain((await api.updatePet({ ...pet, status: 'bogus' })).status);
  69 |   },
  70 | );
  71 | 
  72 | t.testWith(
  73 |   'TC-PSN-013',
  74 |   'updatePetWithForm with a status outside the enum is rejected',
  75 |   'P1',
  76 |   { negative: true, requirement: 'RQ-PET-FRM', risks: ['R-06'], known: ['DEF-006'] },
  77 |   async ({ api, pet }) => {
  78 |     expect([400, 405]).toContain(
  79 |       (await api.updatePetWithForm(pet.id!, { name: 'x', status: 'bogus' })).status,
  80 |     );
  81 |   },
  82 | );
  83 | 
```