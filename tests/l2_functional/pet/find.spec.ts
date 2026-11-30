import { makePet, type Pet } from '../../../src/qa/models.js';
import type { PetstoreClient, ApiResponse } from '../../../src/qa/client.js';
import { cases, expect } from '../../../src/qa/test.js';

const t = cases({ level: 'L2', requirement: 'RQ-PET-FBS', risks: ['R-14'] });

const idsOf = (r: ApiResponse): (number | bigint)[] => {
  expect(r.status).toBe(200);
  return r.json<{ id: number | bigint }[]>().map((p) => p.id);
};
const statuses = (r: ApiResponse): string[] => [
  ...new Set(r.json<{ status: string }[]>().map((p) => p.status)),
];

t.test(
  'TC-PET-FBS-001',
  'One status returns the owned pet, no other statuses',
  'P0',
  async ({ api, petFactory }) => {
    const pending = await petFactory({ status: 'pending' });
    expect(idsOf(await api.findPetsByStatus('pending'))).toContain(pending.id);
    expect(statuses(await api.findPetsByStatus('pending'))).toEqual(['pending']);
  },
);

t.testWith(
  'TC-PET-FBS-002',
  'Several status values return the union of matches',
  'P1',
  { known: ['DEF-013'] },
  async ({ api, petFactory }) => {
    const pending = await petFactory({ status: 'pending' });
    const sold = await petFactory({ status: 'sold' });
    const found = idsOf(await api.findPetsByStatus(['pending', 'sold']));
    expect(found).toContain(pending.id);
    expect(found).toContain(sold.id);
  },
);

for (const [label, status] of [
  ['unknown', 'zzz'],
  ['uppercase', 'AVAILABLE'],
  ['whitespace', ' available'],
  ['empty', ''],
] as const) {
  t.testWith(
    'TC-PET-FBS-003',
    'Status outside the enum → 400',
    'P1',
    { param: label, negative: true, risks: ['R-06'] },
    async ({ api }) => {
      expect((await api.findPetsByStatus(status)).status).toBe(400);
    },
  );
}

t.testWith(
  'TC-PET-FBS-004',
  'No status parameter → declared default (available)',
  'P2',
  { risks: ['R-14', 'R-24'], known: ['DEF-026'] },
  async ({ api, pet }) => {
    const r = await api.findPetsByStatus(null);
    expect(idsOf(r)).toContain(pet.id);
    expect(statuses(r)).toEqual(['available']);
  },
);

t.testWith(
  'TC-PET-FBS-005',
  'A mix of valid and invalid status values is rejected (400)',
  'P2',
  { param: 'valid-first', negative: true, known: ['DEF-013'] },
  async ({ api }) => {
    expect((await api.findPetsByStatus(['available', 'zzz'])).status).toBe(400);
  },
);
t.testWith(
  'TC-PET-FBS-005',
  'A mix of valid and invalid status values is rejected (400)',
  'P2',
  { param: 'invalid-first', negative: true },
  async ({ api }) => {
    expect((await api.findPetsByStatus(['zzz', 'available'])).status).toBe(400);
  },
);

t.testWith(
  'TC-PET-FBS-006',
  'Comma-separated status is one invalid value (I-7)',
  'P3',
  { negative: true, risks: ['R-11'], defects: ['DEF-030'] },
  async ({ api }) => {
    expect((await api.findPetsByStatus('available,pending')).status).toBe(400);
  },
);

// ----------------------------------------------------------------------------- findByTags
const g = cases({ level: 'L2', requirement: 'RQ-PET-FBT', risks: ['R-14'] });

async function addTagged(api: PetstoreClient, id: number, ...tagNames: string[]): Promise<Pet> {
  const pet = makePet(id, { tags: tagNames.map((name, i) => ({ id: i + 1, name })) });
  expect((await api.addPet(pet)).status).toBe(200);
  return pet;
}

g.test('TC-PET-FBT-001', 'Filter by one tag returns the owned pet', 'P0', async ({ api, ids, cleanup }) => {
  const tag = ids.tag();
  const pet = await addTagged(api, ids.next(), tag);
  cleanup(() => api.deletePet(pet.id!));
  expect(idsOf(await api.findPetsByTags(tag))).toContain(pet.id);
});

g.test('TC-PET-FBT-002', 'Unknown tag → 200 with an empty list', 'P1', async ({ api, ids }) => {
  expect(idsOf(await api.findPetsByTags(ids.tag()))).toEqual([]);
});

g.testWith(
  'TC-PET-FBT-003',
  'Several tags return the union without duplicates',
  'P2',
  { known: ['DEF-024'] },
  async ({ api, ids, cleanup }) => {
    const tagA = ids.tag();
    const tagB = ids.tag();
    const onlyA = await addTagged(api, ids.next(), tagA);
    const both = await addTagged(api, ids.next(), tagA, tagB);
    for (const p of [onlyA, both]) cleanup(() => api.deletePet(p.id!));
    expect(idsOf(await api.findPetsByTags([tagA, tagB])).sort()).toEqual([onlyA.id, both.id].sort());
  },
);

g.testWith(
  'TC-PET-FBT-004',
  'Without the tags parameter → 400 (I-3)',
  'P2',
  { negative: true },
  async ({ api }) => {
    expect((await api.findPetsByTags(null)).status).toBe(400);
  },
);

g.test(
  'TC-PET-FBT-005',
  'Tag matching is case-sensitive (uppercase tag → empty)',
  'P3',
  async ({ api, ids, cleanup }) => {
    const tag = ids.tag();
    const pet = await addTagged(api, ids.next(), tag);
    cleanup(() => api.deletePet(pet.id!));
    expect(idsOf(await api.findPetsByTags(tag.toUpperCase()))).toEqual([]);
  },
);

g.test(
  'TC-PET-FBT-006',
  'A pet with several tags is found by each of them',
  'P1',
  async ({ api, ids, cleanup }) => {
    const tagA = ids.tag();
    const tagB = ids.tag();
    const pet = await addTagged(api, ids.next(), tagA, tagB);
    cleanup(() => api.deletePet(pet.id!));
    expect(idsOf(await api.findPetsByTags(tagA))).toContain(pet.id);
    expect(idsOf(await api.findPetsByTags(tagB))).toContain(pet.id);
  },
);

g.testWith(
  'TC-PET-FBT-007',
  'Comma-separated tags are one unknown tag (I-7)',
  'P3',
  { risks: ['R-11'], defects: ['DEF-030'] },
  async ({ api }) => {
    expect(idsOf(await api.findPetsByTags('tag1,tag2'))).toEqual([]);
  },
);
