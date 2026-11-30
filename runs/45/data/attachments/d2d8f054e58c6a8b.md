# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/pet/add-pet.spec.ts >> TC-PET-ADD-008 >> id omitted (optional field) never yields 5xx
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBeLessThan(expected)

Expected: < 500
Received:   500
```

# Test source

```ts
  4   | import { cases, expect } from '../../../src/qa/test.js';
  5   | 
  6   | const t = cases({ level: 'L2', requirement: 'RQ-PET-ADD', risks: ['R-06'] });
  7   | 
  8   | t.test(
  9   |   'TC-PET-ADD-001',
  10  |   'Add a valid pet: 200, body conforms, retrievable',
  11  |   'P0',
  12  |   async ({ api, ids, cleanup }) => {
  13  |     const pet = makePet(ids.next(), { name: ids.name('dog') });
  14  |     cleanup(() => api.deletePet(pet.id!));
  15  |     const r = await api.addPet(pet);
  16  |     expect(r.status).toBe(200);
  17  |     assertConforms(r, 'post', '/pet');
  18  |     expect((await api.getPet(pet.id!)).json()).toEqual({ ...pet, tags: [] });
  19  |   },
  20  | );
  21  | 
  22  | t.testWith(
  23  |   'TC-PET-ADD-002',
  24  |   'Add a pet with an XML body',
  25  |   'P1',
  26  |   { risks: ['R-16'] },
  27  |   async ({ api, ids, cleanup }) => {
  28  |     const pet = makePet(ids.next(), { name: ids.name('xml') });
  29  |     cleanup(() => api.deletePet(pet.id!));
  30  |     expect((await api.addPet(xmlBody('Pet', pet), { contentType: XML_TYPE })).status).toBe(200);
  31  |     expect((await api.getPet(pet.id!)).json().name).toBe(pet.name);
  32  |   },
  33  | );
  34  | 
  35  | t.testWith(
  36  |   'TC-PET-ADD-003',
  37  |   'Add a pet with a form body (declared media type)',
  38  |   'P1',
  39  |   { risks: ['R-16'] },
  40  |   async ({ api, ids, cleanup }) => {
  41  |     const id = ids.next();
  42  |     cleanup(() => api.deletePet(id));
  43  |     const r = await api.addPet(
  44  |       { id, name: ids.name('form'), status: 'available' },
  45  |       { contentType: 'application/x-www-form-urlencoded' },
  46  |     );
  47  |     expect(r.status).toBe(200);
  48  |     expect((await api.getPet(id)).json().name).toBe(r.json().name);
  49  |   },
  50  | );
  51  | 
  52  | t.test(
  53  |   'TC-PET-ADD-004',
  54  |   'Nested category and tags are echoed and persisted',
  55  |   'P1',
  56  |   async ({ api, ids, cleanup }) => {
  57  |     const pet = makePet(ids.next(), {
  58  |       category: { id: 5, name: 'Dogs' },
  59  |       tags: [{ id: ids.next(), name: ids.tag() }],
  60  |     });
  61  |     cleanup(() => api.deletePet(pet.id!));
  62  |     const r = await api.addPet(pet);
  63  |     expect(r.json().category).toEqual({ id: 5, name: 'Dogs' });
  64  |     expect((await api.getPet(pet.id!)).json().tags).toEqual(pet.tags);
  65  |   },
  66  | );
  67  | 
  68  | t.test('TC-PET-ADD-005', 'Unicode name round-trips unchanged', 'P2', async ({ api, petFactory }) => {
  69  |   const pet = await petFactory({ name: 'кот 🐈 naïve' });
  70  |   expect((await api.getPet(pet.id!)).json().name).toBe('кот 🐈 naïve');
  71  | });
  72  | 
  73  | t.testWith(
  74  |   'TC-PET-ADD-006',
  75  |   'int64 max id is accepted (upper boundary)',
  76  |   'P2',
  77  |   { risks: ['R-15'] },
  78  |   async ({ api, cleanup }) => {
  79  |     cleanup(() => api.deletePet(INT64_MAX));
  80  |     const r = await api.addPet(makePet(INT64_MAX, { name: 'maxint' }));
  81  |     expect(r.status).toBe(200);
  82  |     expect(r.body).toContain('"id":9223372036854775807');
  83  |     expect((await api.getPet(INT64_MAX)).status).toBe(200);
  84  |   },
  85  | );
  86  | 
  87  | t.testWith(
  88  |   'TC-PET-ADD-007',
  89  |   'photoUrls must be an array → 400 for a string',
  90  |   'P1',
  91  |   { negative: true },
  92  |   async ({ api, ids }) => {
  93  |     expect((await api.addPet({ id: ids.next(), name: 'x', photoUrls: 'not-a-list' })).status).toBe(400);
  94  |   },
  95  | );
  96  | 
  97  | t.testWith(
  98  |   'TC-PET-ADD-008',
  99  |   'id omitted (optional field) never yields 5xx',
  100 |   'P1',
  101 |   { negative: true, risks: ['R-07'], known: ['DEF-008'] },
  102 |   async ({ api, ids, cleanup }) => {
  103 |     const r = await api.addPet({ name: ids.name('noid'), photoUrls: ['https://x/1.jpg'] });
> 104 |     expect(r.status).toBeLessThan(500);
      |                      ^ Error: expect(received).toBeLessThan(expected)
  105 |     const id = (r.jsonSafe as { id?: number } | undefined)?.id ?? 0;
  106 |     cleanup(() => api.deletePet(id));
  107 |   },
  108 | );
  109 | 
  110 | t.test('TC-PET-ADD-009', 'Unknown fields are ignored and not echoed', 'P3', async ({ api, petFactory }) => {
  111 |   const pet = await petFactory({ hacker: 'field' });
  112 |   expect((await api.getPet(pet.id!)).json()).not.toHaveProperty('hacker');
  113 | });
  114 | 
  115 | t.testWith(
  116 |   'TC-PET-ADD-010',
  117 |   'Adding a pet with an existing id replaces it',
  118 |   'P3',
  119 |   { risks: ['R-08'] },
  120 |   async ({ api, pet }) => {
  121 |     expect((await api.addPet({ ...pet, name: 'REPLACED' })).status).toBe(200);
  122 |     expect((await api.getPet(pet.id!)).json().name).toBe('REPLACED');
  123 |   },
  124 | );
  125 | 
  126 | t.test('TC-PET-ADD-011', 'status: null is stored as no status', 'P3', async ({ api, petFactory }) => {
  127 |   const pet = await petFactory({ status: undefined });
  128 |   const stored = (await api.getPet(pet.id!)).json() as { status?: string };
  129 |   expect(stored.status ?? null).toBeNull();
  130 | });
  131 | 
  132 | t.testWith(
  133 |   'TC-PET-ADD-012',
  134 |   'Content-Type with a charset parameter is accepted',
  135 |   'P3',
  136 |   { risks: ['R-16'] },
  137 |   async ({ api, pet }) => {
  138 |     const again = await api.addPet(
  139 |       { ...pet, name: 'charset' },
  140 |       { contentType: 'application/json; charset=utf-8' },
  141 |     );
  142 |     expect(again.status).toBe(200);
  143 |   },
  144 | );
  145 | 
```