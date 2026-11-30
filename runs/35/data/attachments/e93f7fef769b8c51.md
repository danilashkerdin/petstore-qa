# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/pet/find.spec.ts >> TC-PET-FBS-005 [valid-first] >> A mix of valid and invalid status values is rejected (400)
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 400
Received: 200
```

# Test source

```ts
  1   | import { makePet, type Pet } from '../../../src/qa/models.js';
  2   | import type { PetstoreClient, ApiResponse } from '../../../src/qa/client.js';
  3   | import { cases, expect } from '../../../src/qa/test.js';
  4   | 
  5   | const t = cases({ level: 'L2', requirement: 'RQ-PET-FBS', risks: ['R-14'] });
  6   | 
  7   | const idsOf = (r: ApiResponse): (number | bigint)[] => {
  8   |   expect(r.status).toBe(200);
  9   |   return r.json<{ id: number | bigint }[]>().map((p) => p.id);
  10  | };
  11  | const statuses = (r: ApiResponse): string[] => [
  12  |   ...new Set(r.json<{ status: string }[]>().map((p) => p.status)),
  13  | ];
  14  | 
  15  | t.test(
  16  |   'TC-PET-FBS-001',
  17  |   'One status returns the owned pet, no other statuses',
  18  |   'P0',
  19  |   async ({ api, petFactory }) => {
  20  |     const pending = await petFactory({ status: 'pending' });
  21  |     expect(idsOf(await api.findPetsByStatus('pending'))).toContain(pending.id);
  22  |     expect(statuses(await api.findPetsByStatus('pending'))).toEqual(['pending']);
  23  |   },
  24  | );
  25  | 
  26  | t.testWith(
  27  |   'TC-PET-FBS-002',
  28  |   'Several status values return the union of matches',
  29  |   'P1',
  30  |   { known: ['DEF-013'] },
  31  |   async ({ api, petFactory }) => {
  32  |     const pending = await petFactory({ status: 'pending' });
  33  |     const sold = await petFactory({ status: 'sold' });
  34  |     const found = idsOf(await api.findPetsByStatus(['pending', 'sold']));
  35  |     expect(found).toContain(pending.id);
  36  |     expect(found).toContain(sold.id);
  37  |   },
  38  | );
  39  | 
  40  | for (const [label, status] of [
  41  |   ['unknown', 'zzz'],
  42  |   ['uppercase', 'AVAILABLE'],
  43  |   ['whitespace', ' available'],
  44  |   ['empty', ''],
  45  | ] as const) {
  46  |   t.testWith(
  47  |     'TC-PET-FBS-003',
  48  |     'Status outside the enum → 400',
  49  |     'P1',
  50  |     { param: label, negative: true, risks: ['R-06'] },
  51  |     async ({ api }) => {
  52  |       expect((await api.findPetsByStatus(status)).status).toBe(400);
  53  |     },
  54  |   );
  55  | }
  56  | 
  57  | t.testWith(
  58  |   'TC-PET-FBS-004',
  59  |   'No status parameter → declared default (available)',
  60  |   'P2',
  61  |   { risks: ['R-14', 'R-24'], known: ['DEF-026'] },
  62  |   async ({ api, pet }) => {
  63  |     const r = await api.findPetsByStatus(null);
  64  |     expect(idsOf(r)).toContain(pet.id);
  65  |     expect(statuses(r)).toEqual(['available']);
  66  |   },
  67  | );
  68  | 
  69  | t.testWith(
  70  |   'TC-PET-FBS-005',
  71  |   'A mix of valid and invalid status values is rejected (400)',
  72  |   'P2',
  73  |   { param: 'valid-first', negative: true, known: ['DEF-013'] },
  74  |   async ({ api }) => {
> 75  |     expect((await api.findPetsByStatus(['available', 'zzz'])).status).toBe(400);
      |                                                                       ^ Error: expect(received).toBe(expected) // Object.is equality
  76  |   },
  77  | );
  78  | t.testWith(
  79  |   'TC-PET-FBS-005',
  80  |   'A mix of valid and invalid status values is rejected (400)',
  81  |   'P2',
  82  |   { param: 'invalid-first', negative: true },
  83  |   async ({ api }) => {
  84  |     expect((await api.findPetsByStatus(['zzz', 'available'])).status).toBe(400);
  85  |   },
  86  | );
  87  | 
  88  | t.testWith(
  89  |   'TC-PET-FBS-006',
  90  |   'Comma-separated status is one invalid value (I-7)',
  91  |   'P3',
  92  |   { negative: true, risks: ['R-11'], defects: ['DEF-030'] },
  93  |   async ({ api }) => {
  94  |     expect((await api.findPetsByStatus('available,pending')).status).toBe(400);
  95  |   },
  96  | );
  97  | 
  98  | // ----------------------------------------------------------------------------- findByTags
  99  | const g = cases({ level: 'L2', requirement: 'RQ-PET-FBT', risks: ['R-14'] });
  100 | 
  101 | async function addTagged(api: PetstoreClient, id: number, ...tagNames: string[]): Promise<Pet> {
  102 |   const pet = makePet(id, { tags: tagNames.map((name, i) => ({ id: i + 1, name })) });
  103 |   expect((await api.addPet(pet)).status).toBe(200);
  104 |   return pet;
  105 | }
  106 | 
  107 | g.test('TC-PET-FBT-001', 'Filter by one tag returns the owned pet', 'P0', async ({ api, ids, cleanup }) => {
  108 |   const tag = ids.tag();
  109 |   const pet = await addTagged(api, ids.next(), tag);
  110 |   cleanup(() => api.deletePet(pet.id!));
  111 |   expect(idsOf(await api.findPetsByTags(tag))).toContain(pet.id);
  112 | });
  113 | 
  114 | g.test('TC-PET-FBT-002', 'Unknown tag → 200 with an empty list', 'P1', async ({ api, ids }) => {
  115 |   expect(idsOf(await api.findPetsByTags(ids.tag()))).toEqual([]);
  116 | });
  117 | 
  118 | g.testWith(
  119 |   'TC-PET-FBT-003',
  120 |   'Several tags return the union without duplicates',
  121 |   'P2',
  122 |   { known: ['DEF-024'] },
  123 |   async ({ api, ids, cleanup }) => {
  124 |     const tagA = ids.tag();
  125 |     const tagB = ids.tag();
  126 |     const onlyA = await addTagged(api, ids.next(), tagA);
  127 |     const both = await addTagged(api, ids.next(), tagA, tagB);
  128 |     for (const p of [onlyA, both]) cleanup(() => api.deletePet(p.id!));
  129 |     expect(idsOf(await api.findPetsByTags([tagA, tagB])).sort()).toEqual([onlyA.id, both.id].sort());
  130 |   },
  131 | );
  132 | 
  133 | g.testWith(
  134 |   'TC-PET-FBT-004',
  135 |   'Without the tags parameter → 400 (I-3)',
  136 |   'P2',
  137 |   { negative: true },
  138 |   async ({ api }) => {
  139 |     expect((await api.findPetsByTags(null)).status).toBe(400);
  140 |   },
  141 | );
  142 | 
  143 | g.test(
  144 |   'TC-PET-FBT-005',
  145 |   'Tag matching is case-sensitive (uppercase tag → empty)',
  146 |   'P3',
  147 |   async ({ api, ids, cleanup }) => {
  148 |     const tag = ids.tag();
  149 |     const pet = await addTagged(api, ids.next(), tag);
  150 |     cleanup(() => api.deletePet(pet.id!));
  151 |     expect(idsOf(await api.findPetsByTags(tag.toUpperCase()))).toEqual([]);
  152 |   },
  153 | );
  154 | 
  155 | g.test(
  156 |   'TC-PET-FBT-006',
  157 |   'A pet with several tags is found by each of them',
  158 |   'P1',
  159 |   async ({ api, ids, cleanup }) => {
  160 |     const tagA = ids.tag();
  161 |     const tagB = ids.tag();
  162 |     const pet = await addTagged(api, ids.next(), tagA, tagB);
  163 |     cleanup(() => api.deletePet(pet.id!));
  164 |     expect(idsOf(await api.findPetsByTags(tagA))).toContain(pet.id);
  165 |     expect(idsOf(await api.findPetsByTags(tagB))).toContain(pet.id);
  166 |   },
  167 | );
  168 | 
  169 | g.testWith(
  170 |   'TC-PET-FBT-007',
  171 |   'Comma-separated tags are one unknown tag (I-7)',
  172 |   'P3',
  173 |   { risks: ['R-11'], defects: ['DEF-030'] },
  174 |   async ({ api }) => {
  175 |     expect(idsOf(await api.findPetsByTags('tag1,tag2'))).toEqual([]);
```