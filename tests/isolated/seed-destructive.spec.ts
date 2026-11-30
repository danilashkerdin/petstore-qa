import { cases, expect } from '../../src/qa/test.js';
import type { PetstoreClient } from '../../src/qa/client.js';

/** Destructive to the seed records (pets 1–10, orders 1–3). Every case restores what it touched so the
 * cases stay independent of each other and of their execution order. */
const t = cases({
  level: 'L2',
  requirement: 'RQ-STATE-INT',
  risks: ['R-08'],
  destructive: true,
  known: ['DEF-009'],
});

const SEED_PET = 1;
const SEED_ORDER = 1;

const seedPet = async (api: PetstoreClient, cleanup: (fn: () => Promise<unknown>) => void) => {
  const pet = (await api.getPet(SEED_PET)).json();
  expect(pet.name).toBe('Cat 1');
  cleanup(() => api.updatePet(pet));
  return pet;
};
const seedOrder = async (api: PetstoreClient, cleanup: (fn: () => Promise<unknown>) => void) => {
  const order = (await api.getOrder(SEED_ORDER)).json<{ quantity: number }>();
  expect(order.quantity).toBe(100);
  cleanup(() => api.placeOrder(order));
  return order;
};

t.testWith(
  'TC-SED-001',
  'id 1.5 must not be truncated to 1 and overwrite seed pet 1',
  'P1',
  { negative: true },
  async ({ api, cleanup }) => {
    const pet = await seedPet(api, cleanup);
    const r = await api.addPet(`{"id": 1.5, "name": "FLOAT", "photoUrls": []}`);
    expect(r.status).toBe(400);
    expect((await api.getPet(SEED_PET)).json().name).toBe(pet.name);
  },
);

t.testWith(
  'TC-SED-002',
  'id "1" (string) must not be coerced to 1 and overwrite seed pet 1',
  'P1',
  { negative: true },
  async ({ api, cleanup }) => {
    const pet = await seedPet(api, cleanup);
    const r = await api.addPet('{"id": "1", "name": "STRID", "photoUrls": []}');
    expect(r.status).toBe(400);
    expect((await api.getPet(SEED_PET)).json().name).toBe(pet.name);
  },
);

t.testWith(
  'TC-SED-003',
  'Deleting seed order 1 removes its quantity from inventory (I-1)',
  'P2',
  { requirement: 'RQ-INV-GET', risks: ['R-02'], known: [] },
  async ({ api, cleanup }) => {
    const order = await seedOrder(api, cleanup);
    const before = (await api.getInventory()).json<Record<string, number>>();
    expect((await api.deleteOrder(SEED_ORDER)).status).toBe(200);
    const after = (await api.getInventory()).json<Record<string, number>>();
    expect(after.placed ?? 0).toBe((before.placed ?? 0) - order.quantity);
  },
);

t.testWith(
  'TC-SED-004',
  'PUT on a seed pet is persisted',
  'P2',
  { requirement: 'RQ-PET-UPD', known: [] },
  async ({ api, cleanup, ids }) => {
    const pet = await seedPet(api, cleanup);
    const name = ids.name('seed-updated');
    expect((await api.updatePet({ ...pet, name })).status).toBe(200);
    expect((await api.getPet(SEED_PET)).json().name).toBe(name);
  },
);

t.testWith(
  'TC-SED-005',
  'findByTags on the seed data: tag1 → pets {1, 4, 7}',
  'P3',
  { requirement: 'RQ-PET-FBT', risks: ['R-14'], known: [] },
  async ({ api, cleanup }) => {
    await seedPet(api, cleanup);
    const found = (await api.findPetsByTags('tag1'))
      .json<{ id: number }[]>()
      .map((p) => p.id)
      .sort();
    expect(found).toEqual([1, 4, 7]);
  },
);
