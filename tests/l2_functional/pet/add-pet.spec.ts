import { XML_TYPE, assertConforms } from '../../../src/qa/contract/index.js';
import { INT64_MAX } from '../../../src/qa/fixtures.js';
import { makePet, xmlBody } from '../../../src/qa/models.js';
import { cases, expect } from '../../../src/qa/test.js';

const t = cases({ level: 'L2', requirement: 'RQ-PET-ADD', risks: ['R-06'] });

t.test(
  'TC-PET-ADD-001',
  'Add a valid pet: 200, body conforms, retrievable',
  'P0',
  async ({ api, ids, cleanup }) => {
    const pet = makePet(ids.next(), { name: ids.name('dog') });
    cleanup(() => api.deletePet(pet.id!));
    const r = await api.addPet(pet);
    expect(r.status).toBe(200);
    assertConforms(r, 'post', '/pet');
    expect((await api.getPet(pet.id!)).json()).toEqual({ ...pet, tags: [] });
  },
);

t.testWith(
  'TC-PET-ADD-002',
  'Add a pet with an XML body',
  'P1',
  { risks: ['R-16'] },
  async ({ api, ids, cleanup }) => {
    const pet = makePet(ids.next(), { name: ids.name('xml') });
    cleanup(() => api.deletePet(pet.id!));
    expect((await api.addPet(xmlBody('Pet', pet), { contentType: XML_TYPE })).status).toBe(200);
    expect((await api.getPet(pet.id!)).json().name).toBe(pet.name);
  },
);

t.testWith(
  'TC-PET-ADD-003',
  'Add a pet with a form body (declared media type)',
  'P1',
  { risks: ['R-16'] },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    const r = await api.addPet(
      { id, name: ids.name('form'), status: 'available' },
      { contentType: 'application/x-www-form-urlencoded' },
    );
    expect(r.status).toBe(200);
    expect((await api.getPet(id)).json().name).toBe(r.json().name);
  },
);

t.test(
  'TC-PET-ADD-004',
  'Nested category and tags are echoed and persisted',
  'P1',
  async ({ api, ids, cleanup }) => {
    const pet = makePet(ids.next(), {
      category: { id: 5, name: 'Dogs' },
      tags: [{ id: ids.next(), name: ids.tag() }],
    });
    cleanup(() => api.deletePet(pet.id!));
    const r = await api.addPet(pet);
    expect(r.json().category).toEqual({ id: 5, name: 'Dogs' });
    expect((await api.getPet(pet.id!)).json().tags).toEqual(pet.tags);
  },
);

t.test('TC-PET-ADD-005', 'Unicode name round-trips unchanged', 'P2', async ({ api, petFactory }) => {
  const pet = await petFactory({ name: 'кот 🐈 naïve' });
  expect((await api.getPet(pet.id!)).json().name).toBe('кот 🐈 naïve');
});

t.testWith(
  'TC-PET-ADD-006',
  'int64 max id is accepted (upper boundary)',
  'P2',
  { risks: ['R-15'] },
  async ({ api, cleanup }) => {
    cleanup(() => api.deletePet(INT64_MAX));
    const r = await api.addPet(makePet(INT64_MAX, { name: 'maxint' }));
    expect(r.status).toBe(200);
    expect(r.body).toContain('"id":9223372036854775807');
    expect((await api.getPet(INT64_MAX)).status).toBe(200);
  },
);

t.testWith(
  'TC-PET-ADD-007',
  'photoUrls must be an array → 400 for a string',
  'P1',
  { negative: true },
  async ({ api, ids }) => {
    expect((await api.addPet({ id: ids.next(), name: 'x', photoUrls: 'not-a-list' })).status).toBe(400);
  },
);

t.testWith(
  'TC-PET-ADD-008',
  'id omitted (optional field) never yields 5xx',
  'P1',
  { negative: true, risks: ['R-07'], known: ['DEF-008'] },
  async ({ api, ids, cleanup }) => {
    const r = await api.addPet({ name: ids.name('noid'), photoUrls: ['https://x/1.jpg'] });
    expect(r.status).toBeLessThan(500);
    const id = (r.jsonSafe as { id?: number } | undefined)?.id ?? 0;
    cleanup(() => api.deletePet(id));
  },
);

t.test('TC-PET-ADD-009', 'Unknown fields are ignored and not echoed', 'P3', async ({ api, petFactory }) => {
  const pet = await petFactory({ hacker: 'field' });
  expect((await api.getPet(pet.id!)).json()).not.toHaveProperty('hacker');
});

t.testWith(
  'TC-PET-ADD-010',
  'Adding a pet with an existing id replaces it',
  'P3',
  { risks: ['R-08'] },
  async ({ api, pet }) => {
    expect((await api.addPet({ ...pet, name: 'REPLACED' })).status).toBe(200);
    expect((await api.getPet(pet.id!)).json().name).toBe('REPLACED');
  },
);

t.test('TC-PET-ADD-011', 'status: null is stored as no status', 'P3', async ({ api, petFactory }) => {
  const pet = await petFactory({ status: undefined });
  const stored = (await api.getPet(pet.id!)).json() as { status?: string };
  expect(stored.status ?? null).toBeNull();
});

t.testWith(
  'TC-PET-ADD-012',
  'Content-Type with a charset parameter is accepted',
  'P3',
  { risks: ['R-16'] },
  async ({ api, pet }) => {
    const again = await api.addPet(
      { ...pet, name: 'charset' },
      { contentType: 'application/json; charset=utf-8' },
    );
    expect(again.status).toBe(200);
  },
);
