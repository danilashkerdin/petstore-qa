import { MISSING_ID } from '../../../src/qa/fixtures.js';
import type { Dict } from '../../../src/qa/models.js';
import type { PetFactory } from '../../../src/qa/fixtures.js';
import type { RunIds } from '../../../src/qa/ids.js';
import { cases, expect } from '../../../src/qa/test.js';

const t = cases({ level: 'L2', requirement: 'RQ-PET-FRM', risks: ['R-05'] });

/** A pet with every field set, so partial updates can be checked for data loss. */
const richPet = async (petFactory: PetFactory, ids: RunIds): Promise<Dict> =>
  petFactory({
    status: 'sold',
    category: { id: 3, name: 'Lions' },
    tags: [{ id: ids.next(), name: ids.tag() }],
    photoUrls: ['https://example.com/a.jpg', 'https://example.com/b.jpg'],
  });

t.test(
  'TC-PET-FRM-001',
  'Update name and status: persisted, other fields intact',
  'P0',
  async ({ api, petFactory, ids }) => {
    const pet = await richPet(petFactory, ids);
    expect(
      (await api.updatePetWithForm(pet.id as number, { name: 'renamed', status: 'available' })).status,
    ).toBe(200);
    const got = (await api.getPet(pet.id as number)).json() as Dict;
    expect([got.name, got.status]).toEqual(['renamed', 'available']);
    expect(got.category).toEqual(pet.category);
    expect(got.tags).toEqual(pet.tags);
    expect(got.photoUrls).toEqual(pet.photoUrls);
  },
);

t.testWith(
  'TC-PET-FRM-002',
  'Update only name: status must be preserved (partial update)',
  'P1',
  { known: ['DEF-010'] },
  async ({ api, petFactory, ids }) => {
    const pet = await richPet(petFactory, ids);
    expect((await api.updatePetWithForm(pet.id as number, { name: 'only-name' })).status).toBe(200);
    expect((await api.getPet(pet.id as number)).json().status).toBe('sold');
  },
);

t.testWith(
  'TC-PET-FRM-003',
  'Update only status: accepted, name preserved',
  'P2',
  { known: ['DEF-023'] },
  async ({ api, petFactory, ids }) => {
    const pet = await richPet(petFactory, ids);
    expect((await api.updatePetWithForm(pet.id as number, { status: 'available' })).status).toBe(200);
    const got = (await api.getPet(pet.id as number)).json() as Dict;
    expect([got.name, got.status]).toEqual([pet.name, 'available']);
  },
);

t.testWith(
  'TC-PET-FRM-004',
  'No parameters at all → 4xx (nothing to update)',
  'P3',
  { negative: true, risks: ['R-07'] },
  async ({ api, pet }) => {
    const r = await api.updatePetWithForm(pet.id!, {});
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

t.testWith(
  'TC-PET-FRM-005',
  'Non-existent pet → 404',
  'P1',
  { negative: true, risks: ['R-08'] },
  async ({ api }) => {
    expect((await api.updatePetWithForm(MISSING_ID, { name: 'x', status: 'available' })).status).toBe(404);
  },
);

// ----------------------------------------------------------------------------- uploadImage
const u = cases({ level: 'L2', requirement: 'RQ-PET-UPL', risks: ['R-22'] });

u.test('TC-PET-UPL-001', 'Upload an octet-stream body → 200', 'P0', async ({ api, pet }) => {
  const r = await api.uploadImage(
    pet.id!,
    Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n'), Buffer.alloc(64)]),
  );
  expect(r.status).toBe(200);
  expect(r.headers.get('content-type')).toContain('application/json');
});

u.testWith(
  'TC-PET-UPL-002',
  'Response is an ApiResponse {code, type, message}',
  'P2',
  { risks: ['R-22', 'R-12'], known: ['DEF-022'] },
  async ({ api, pet }) => {
    const body = (await api.uploadImage(pet.id!)).json();
    expect(Object.keys(body)).toEqual(expect.arrayContaining(['code', 'type', 'message']));
    expect(body).not.toHaveProperty('photoUrls');
  },
);

u.testWith(
  'TC-PET-UPL-003',
  'Upload for a non-existent pet → 404',
  'P1',
  { negative: true, risks: ['R-08'] },
  async ({ api }) => {
    expect((await api.uploadImage(MISSING_ID)).status).toBe(404);
  },
);

u.test('TC-PET-UPL-004', 'additionalMetadata query parameter is accepted', 'P2', async ({ api, pet }) => {
  expect((await api.uploadImage(pet.id!, undefined, { additionalMetadata: 'dog photo #1' })).status).toBe(
    200,
  );
});
