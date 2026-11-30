import { makePet } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

/** Poison: pets with missing required fields (DEF-005) or a non-enum status (DEF-006) persist as broken records. */
const t = cases({
  level: 'L2',
  requirement: 'RQ-PET-ADD',
  risks: ['R-06'],
  poison: true,
  known: ['DEF-005'],
});

t.testWith(
  'TC-PSN-008',
  'addPet without name (required) is rejected with 405',
  'P1',
  { negative: true },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    expect((await api.addPet({ id, photoUrls: [] })).status).toBe(405);
  },
);

t.testWith(
  'TC-PSN-009',
  'addPet without photoUrls (required) is rejected with 405',
  'P1',
  { negative: true },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    expect((await api.addPet({ id, name: 'no-photos' })).status).toBe(405);
  },
);

t.testWith(
  'TC-PSN-010',
  'addPet with a status outside the enum is rejected with 405',
  'P1',
  { negative: true, known: ['DEF-006'] },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    expect((await api.addPet(makePet(id, { status: 'bogus' }))).status).toBe(405);
  },
);

t.testWith(
  'TC-PSN-011',
  'updatePet without name is rejected and keeps the stored name',
  'P1',
  { negative: true, requirement: 'RQ-PET-UPD', risks: ['R-05', 'R-06'] },
  async ({ api, pet }) => {
    const { id, ...body } = pet;
    const r = await api.updatePet(body);
    expect([400, 405]).toContain(r.status);
    expect((await api.getPet(id!)).json().name).toBe(pet.name);
  },
);

t.testWith(
  'TC-PSN-012',
  'updatePet with a status outside the enum is rejected',
  'P1',
  { negative: true, requirement: 'RQ-PET-UPD', risks: ['R-06'], known: ['DEF-006'] },
  async ({ api, pet }) => {
    expect([400, 405]).toContain((await api.updatePet({ ...pet, status: 'bogus' })).status);
  },
);

t.testWith(
  'TC-PSN-013',
  'updatePetWithForm with a status outside the enum is rejected',
  'P1',
  { negative: true, requirement: 'RQ-PET-FRM', risks: ['R-06'], known: ['DEF-006'] },
  async ({ api, pet }) => {
    expect([400, 405]).toContain(
      (await api.updatePetWithForm(pet.id!, { name: 'x', status: 'bogus' })).status,
    );
  },
);
