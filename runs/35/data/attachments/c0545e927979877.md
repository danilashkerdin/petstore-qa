# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/pet/form-and-upload.spec.ts >> TC-PET-FRM-003 >> Update only status: accepted, name preserved
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 200
Received: 400
```

# Test source

```ts
  1   | import { MISSING_ID } from '../../../src/qa/fixtures.js';
  2   | import type { Dict } from '../../../src/qa/models.js';
  3   | import type { PetFactory } from '../../../src/qa/fixtures.js';
  4   | import type { RunIds } from '../../../src/qa/ids.js';
  5   | import { cases, expect } from '../../../src/qa/test.js';
  6   | 
  7   | const t = cases({ level: 'L2', requirement: 'RQ-PET-FRM', risks: ['R-05'] });
  8   | 
  9   | /** A pet with every field set, so partial updates can be checked for data loss. */
  10  | const richPet = async (petFactory: PetFactory, ids: RunIds): Promise<Dict> =>
  11  |   petFactory({
  12  |     status: 'sold',
  13  |     category: { id: 3, name: 'Lions' },
  14  |     tags: [{ id: ids.next(), name: ids.tag() }],
  15  |     photoUrls: ['https://example.com/a.jpg', 'https://example.com/b.jpg'],
  16  |   });
  17  | 
  18  | t.test(
  19  |   'TC-PET-FRM-001',
  20  |   'Update name and status: persisted, other fields intact',
  21  |   'P0',
  22  |   async ({ api, petFactory, ids }) => {
  23  |     const pet = await richPet(petFactory, ids);
  24  |     expect(
  25  |       (await api.updatePetWithForm(pet.id as number, { name: 'renamed', status: 'available' })).status,
  26  |     ).toBe(200);
  27  |     const got = (await api.getPet(pet.id as number)).json() as Dict;
  28  |     expect([got.name, got.status]).toEqual(['renamed', 'available']);
  29  |     expect(got.category).toEqual(pet.category);
  30  |     expect(got.tags).toEqual(pet.tags);
  31  |     expect(got.photoUrls).toEqual(pet.photoUrls);
  32  |   },
  33  | );
  34  | 
  35  | t.testWith(
  36  |   'TC-PET-FRM-002',
  37  |   'Update only name: status must be preserved (partial update)',
  38  |   'P1',
  39  |   { known: ['DEF-010'] },
  40  |   async ({ api, petFactory, ids }) => {
  41  |     const pet = await richPet(petFactory, ids);
  42  |     expect((await api.updatePetWithForm(pet.id as number, { name: 'only-name' })).status).toBe(200);
  43  |     expect((await api.getPet(pet.id as number)).json().status).toBe('sold');
  44  |   },
  45  | );
  46  | 
  47  | t.testWith(
  48  |   'TC-PET-FRM-003',
  49  |   'Update only status: accepted, name preserved',
  50  |   'P2',
  51  |   { known: ['DEF-023'] },
  52  |   async ({ api, petFactory, ids }) => {
  53  |     const pet = await richPet(petFactory, ids);
> 54  |     expect((await api.updatePetWithForm(pet.id as number, { status: 'available' })).status).toBe(200);
      |                                                                                             ^ Error: expect(received).toBe(expected) // Object.is equality
  55  |     const got = (await api.getPet(pet.id as number)).json() as Dict;
  56  |     expect([got.name, got.status]).toEqual([pet.name, 'available']);
  57  |   },
  58  | );
  59  | 
  60  | t.testWith(
  61  |   'TC-PET-FRM-004',
  62  |   'No parameters at all → 4xx (nothing to update)',
  63  |   'P3',
  64  |   { negative: true, risks: ['R-07'] },
  65  |   async ({ api, pet }) => {
  66  |     const r = await api.updatePetWithForm(pet.id!, {});
  67  |     expect(r.status).toBeGreaterThanOrEqual(400);
  68  |     expect(r.status).toBeLessThan(500);
  69  |   },
  70  | );
  71  | 
  72  | t.testWith(
  73  |   'TC-PET-FRM-005',
  74  |   'Non-existent pet → 404',
  75  |   'P1',
  76  |   { negative: true, risks: ['R-08'] },
  77  |   async ({ api }) => {
  78  |     expect((await api.updatePetWithForm(MISSING_ID, { name: 'x', status: 'available' })).status).toBe(404);
  79  |   },
  80  | );
  81  | 
  82  | // ----------------------------------------------------------------------------- uploadImage
  83  | const u = cases({ level: 'L2', requirement: 'RQ-PET-UPL', risks: ['R-22'] });
  84  | 
  85  | u.test('TC-PET-UPL-001', 'Upload an octet-stream body → 200', 'P0', async ({ api, pet }) => {
  86  |   const r = await api.uploadImage(
  87  |     pet.id!,
  88  |     Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n'), Buffer.alloc(64)]),
  89  |   );
  90  |   expect(r.status).toBe(200);
  91  |   expect(r.headers.get('content-type')).toContain('application/json');
  92  | });
  93  | 
  94  | u.testWith(
  95  |   'TC-PET-UPL-002',
  96  |   'Response is an ApiResponse {code, type, message}',
  97  |   'P2',
  98  |   { risks: ['R-22', 'R-12'], known: ['DEF-022'] },
  99  |   async ({ api, pet }) => {
  100 |     const body = (await api.uploadImage(pet.id!)).json();
  101 |     expect(Object.keys(body)).toEqual(expect.arrayContaining(['code', 'type', 'message']));
  102 |     expect(body).not.toHaveProperty('photoUrls');
  103 |   },
  104 | );
  105 | 
  106 | u.testWith(
  107 |   'TC-PET-UPL-003',
  108 |   'Upload for a non-existent pet → 404',
  109 |   'P1',
  110 |   { negative: true, risks: ['R-08'] },
  111 |   async ({ api }) => {
  112 |     expect((await api.uploadImage(MISSING_ID)).status).toBe(404);
  113 |   },
  114 | );
  115 | 
  116 | u.test('TC-PET-UPL-004', 'additionalMetadata query parameter is accepted', 'P2', async ({ api, pet }) => {
  117 |   expect((await api.uploadImage(pet.id!, undefined, { additionalMetadata: 'dog photo #1' })).status).toBe(
  118 |     200,
  119 |   );
  120 | });
  121 | 
```