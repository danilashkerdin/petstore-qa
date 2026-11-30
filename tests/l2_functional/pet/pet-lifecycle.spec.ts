import { XML_TYPE, assertConforms, bodyViolations } from '../../../src/qa/contract/index.js';
import { INT64_MAX, INT64_OVERFLOW, MISSING_ID, OWN, own } from '../../../src/qa/fixtures.js';
import { makePet, xmlBody } from '../../../src/qa/models.js';
import { cases, expect } from '../../../src/qa/test.js';

const t = cases({ level: 'L2', requirement: 'RQ-PET-UPD', risks: ['R-05'] });

// ----------------------------------------------------------------------------- PUT /pet
t.test(
  'TC-PET-UPD-001',
  'Update an existing pet: 200, body conforms, changes persisted',
  'P0',
  async ({ api, pet, ids }) => {
    const updated = { ...pet, name: ids.name('updated'), status: 'sold' };
    const r = await api.updatePet(updated);
    expect(r.status).toBe(200);
    assertConforms(r, 'put', '/pet');
    expect((await api.getPet(pet.id!)).json()).toEqual({ ...updated, tags: [] });
  },
);

t.testWith(
  'TC-PET-UPD-002',
  'Update with an XML body is persisted',
  'P1',
  { risks: ['R-16'] },
  async ({ api, pet, ids }) => {
    const updated = { ...pet, name: ids.name('xml-updated') };
    expect((await api.updatePet(xmlBody('Pet', updated), { contentType: XML_TYPE })).status).toBe(200);
    expect((await api.getPet(pet.id!)).json().name).toBe(updated.name);
  },
);

t.testWith(
  'TC-PET-UPD-003',
  'Update with a form body is persisted',
  'P1',
  { risks: ['R-16'] },
  async ({ api, pet }) => {
    const form = { id: pet.id, name: 'form-updated', status: 'available' };
    expect((await api.updatePet(form, { contentType: 'application/x-www-form-urlencoded' })).status).toBe(
      200,
    );
    expect((await api.getPet(pet.id!)).json().name).toBe('form-updated');
  },
);

t.test('TC-PET-UPD-004', 'Response body equals the persisted state', 'P1', async ({ api, pet }) => {
  const r = await api.updatePet({ ...pet, status: 'pending' });
  expect(r.json()).toEqual((await api.getPet(pet.id!)).json());
  expect(r.json().status).toBe('pending');
});

t.testWith(
  'TC-PET-UPD-005',
  'Update a non-existent pet → 404',
  'P0',
  { negative: true, risks: ['R-08'] },
  async ({ api, ids }) => {
    expect((await api.updatePet(makePet(MISSING_ID, { name: ids.name('ghost') }))).status).toBe(404);
  },
);

t.testWith(
  'TC-PET-UPD-006',
  'Update with int64 max id (missing) → 404',
  'P2',
  { negative: true, risks: ['R-15'] },
  async ({ api }) => {
    expect((await api.updatePet(makePet(INT64_MAX, { name: 'ghost' }))).status).toBe(404);
  },
);

t.testWith(
  'TC-PET-UPD-007',
  'Update without id (optional field) never yields 5xx',
  'P1',
  { negative: true, risks: ['R-07'], known: ['DEF-008'] },
  async ({ api, pet }) => {
    const body = Object.fromEntries(Object.entries(pet).filter(([k]) => k !== 'id'));
    const r = await api.updatePet(body);
    expect(r.status).toBeLessThan(500);
  },
);

// ----------------------------------------------------------------------------- GET /pet/{petId}
const PET_ID_CLASSES: [number | bigint | string | typeof OWN, number, string][] = [
  [OWN, 200, 'valid'],
  [MISSING_ID, 404, 'missing'],
  ['abc', 400, 'non-integer'],
  ['1.5', 400, 'float'],
  [INT64_OVERFLOW, 400, 'int64-overflow'],
  [INT64_MAX, 404, 'int64-max'],
  [-1, 404, 'negative'],
  [0, 404, 'zero'],
  ['0x1', 400, 'hex'],
  ['1e3', 400, 'exponent'],
];

const g = cases({ level: 'L2', requirement: 'RQ-PET-GET', risks: ['R-15'] });

g.test('TC-PET-GET-001', 'Get an existing pet: 200 with the stored body', 'P0', async ({ api, pet }) => {
  const r = await api.getPet(pet.id!);
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/pet/{petId}');
  expect(r.json()).toEqual({ ...pet, tags: [] });
});

for (const [value, expected, label] of PET_ID_CLASSES) {
  g.testWith(
    'TC-PET-GET-002',
    'petId equivalence classes and int64 boundaries',
    'P0',
    { param: label, negative: true },
    async ({ api, pet }) => {
      const r = await api.getPet(own(pet.id!, value));
      expect(r.status).toBe(expected);
      if (expected !== 404) expect(bodyViolations(r)).toEqual([]); // 404 bodies are plain text labelled JSON (DEF-016, L1)
    },
  );
}

g.testWith(
  'TC-PET-GET-003',
  'A deleted pet is gone (404)',
  'P1',
  { risks: ['R-09'] },
  async ({ api, pet }) => {
    expect((await api.deletePet(pet.id!)).status).toBe(200);
    expect((await api.getPet(pet.id!)).status).toBe(404);
  },
);

// ----------------------------------------------------------------------------- DELETE /pet/{petId}
const d = cases({ level: 'L2', requirement: 'RQ-PET-DEL', risks: ['R-09'] });

d.test('TC-PET-DEL-001', 'Delete an existing pet: 2xx, then 404', 'P0', async ({ api, pet }) => {
  const r = await api.deletePet(pet.id!);
  expect(r.status).toBeGreaterThanOrEqual(200);
  expect(r.status).toBeLessThan(300);
  expect((await api.getPet(pet.id!)).status).toBe(404);
});

d.testWith(
  'TC-PET-DEL-002',
  'Delete a non-existent pet → 4xx (not a silent 200)',
  'P1',
  { negative: true, known: ['DEF-011'] },
  async ({ api }) => {
    const r = await api.deletePet(MISSING_ID);
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

d.testWith(
  'TC-PET-DEL-003',
  'Delete with a non-integer petId → 400',
  'P1',
  { negative: true, risks: ['R-06'] },
  async ({ api }) => {
    expect((await api.deletePet('abc')).status).toBe(400);
  },
);
