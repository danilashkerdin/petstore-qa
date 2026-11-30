# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/pet/pet-lifecycle.spec.ts >> TC-PET-DEL-002 >> Delete a non-existent pet → 4xx (not a silent 200)
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBeGreaterThanOrEqual(expected)

Expected: >= 400
Received:    200
```

# Test source

```ts
  51  |   expect(r.json().status).toBe('pending');
  52  | });
  53  | 
  54  | t.testWith(
  55  |   'TC-PET-UPD-005',
  56  |   'Update a non-existent pet → 404',
  57  |   'P0',
  58  |   { negative: true, risks: ['R-08'] },
  59  |   async ({ api, ids }) => {
  60  |     expect((await api.updatePet(makePet(MISSING_ID, { name: ids.name('ghost') }))).status).toBe(404);
  61  |   },
  62  | );
  63  | 
  64  | t.testWith(
  65  |   'TC-PET-UPD-006',
  66  |   'Update with int64 max id (missing) → 404',
  67  |   'P2',
  68  |   { negative: true, risks: ['R-15'] },
  69  |   async ({ api }) => {
  70  |     expect((await api.updatePet(makePet(INT64_MAX, { name: 'ghost' }))).status).toBe(404);
  71  |   },
  72  | );
  73  | 
  74  | t.testWith(
  75  |   'TC-PET-UPD-007',
  76  |   'Update without id (optional field) never yields 5xx',
  77  |   'P1',
  78  |   { negative: true, risks: ['R-07'], known: ['DEF-008'] },
  79  |   async ({ api, pet }) => {
  80  |     const body = Object.fromEntries(Object.entries(pet).filter(([k]) => k !== 'id'));
  81  |     const r = await api.updatePet(body);
  82  |     expect(r.status).toBeLessThan(500);
  83  |   },
  84  | );
  85  | 
  86  | // ----------------------------------------------------------------------------- GET /pet/{petId}
  87  | const PET_ID_CLASSES: [number | bigint | string | typeof OWN, number, string][] = [
  88  |   [OWN, 200, 'valid'],
  89  |   [MISSING_ID, 404, 'missing'],
  90  |   ['abc', 400, 'non-integer'],
  91  |   ['1.5', 400, 'float'],
  92  |   [INT64_OVERFLOW, 400, 'int64-overflow'],
  93  |   [INT64_MAX, 404, 'int64-max'],
  94  |   [-1, 404, 'negative'],
  95  |   [0, 404, 'zero'],
  96  |   ['0x1', 400, 'hex'],
  97  |   ['1e3', 400, 'exponent'],
  98  | ];
  99  | 
  100 | const g = cases({ level: 'L2', requirement: 'RQ-PET-GET', risks: ['R-15'] });
  101 | 
  102 | g.test('TC-PET-GET-001', 'Get an existing pet: 200 with the stored body', 'P0', async ({ api, pet }) => {
  103 |   const r = await api.getPet(pet.id!);
  104 |   expect(r.status).toBe(200);
  105 |   assertConforms(r, 'get', '/pet/{petId}');
  106 |   expect(r.json()).toEqual({ ...pet, tags: [] });
  107 | });
  108 | 
  109 | for (const [value, expected, label] of PET_ID_CLASSES) {
  110 |   g.testWith(
  111 |     'TC-PET-GET-002',
  112 |     'petId equivalence classes and int64 boundaries',
  113 |     'P0',
  114 |     { param: label, negative: true },
  115 |     async ({ api, pet }) => {
  116 |       const r = await api.getPet(own(pet.id!, value));
  117 |       expect(r.status).toBe(expected);
  118 |       if (expected !== 404) expect(bodyViolations(r)).toEqual([]); // 404 bodies are plain text labelled JSON (DEF-016, L1)
  119 |     },
  120 |   );
  121 | }
  122 | 
  123 | g.testWith(
  124 |   'TC-PET-GET-003',
  125 |   'A deleted pet is gone (404)',
  126 |   'P1',
  127 |   { risks: ['R-09'] },
  128 |   async ({ api, pet }) => {
  129 |     expect((await api.deletePet(pet.id!)).status).toBe(200);
  130 |     expect((await api.getPet(pet.id!)).status).toBe(404);
  131 |   },
  132 | );
  133 | 
  134 | // ----------------------------------------------------------------------------- DELETE /pet/{petId}
  135 | const d = cases({ level: 'L2', requirement: 'RQ-PET-DEL', risks: ['R-09'] });
  136 | 
  137 | d.test('TC-PET-DEL-001', 'Delete an existing pet: 2xx, then 404', 'P0', async ({ api, pet }) => {
  138 |   const r = await api.deletePet(pet.id!);
  139 |   expect(r.status).toBeGreaterThanOrEqual(200);
  140 |   expect(r.status).toBeLessThan(300);
  141 |   expect((await api.getPet(pet.id!)).status).toBe(404);
  142 | });
  143 | 
  144 | d.testWith(
  145 |   'TC-PET-DEL-002',
  146 |   'Delete a non-existent pet → 4xx (not a silent 200)',
  147 |   'P1',
  148 |   { negative: true, known: ['DEF-011'] },
  149 |   async ({ api }) => {
  150 |     const r = await api.deletePet(MISSING_ID);
> 151 |     expect(r.status).toBeGreaterThanOrEqual(400);
      |                      ^ Error: expect(received).toBeGreaterThanOrEqual(expected)
  152 |     expect(r.status).toBeLessThan(500);
  153 |   },
  154 | );
  155 | 
  156 | d.testWith(
  157 |   'TC-PET-DEL-003',
  158 |   'Delete with a non-integer petId → 400',
  159 |   'P1',
  160 |   { negative: true, risks: ['R-06'] },
  161 |   async ({ api }) => {
  162 |     expect((await api.deletePet('abc')).status).toBe(400);
  163 |   },
  164 | );
  165 | 
```