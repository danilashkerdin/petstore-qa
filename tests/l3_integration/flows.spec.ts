import { XML_TYPE } from '../../src/qa/contract/index.js';
import type { PetstoreClient } from '../../src/qa/client.js';
import { makeUser } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

const t = cases({ level: 'L3', requirement: 'RQ-INV-GET', risks: ['R-02'] });

const inventory = async (api: PetstoreClient): Promise<Record<string, number>> =>
  (await api.getInventory()).json();
const delta = (before: Record<string, number>, after: Record<string, number>, s: string): number =>
  (after[s] ?? 0) - (before[s] ?? 0);

t.testWith(
  'TC-INT-001',
  'Order placement/deletion moves inventory by quantity (I-1)',
  'P0',
  { risks: ['R-02', 'R-15'], defects: ['DEF-031'] },
  async ({ api, petFactory, orderFactory }) => {
    const pet = await petFactory({ status: 'available' });
    const before = await inventory(api);
    const order = await orderFactory({ petId: pet.id!, quantity: 3, status: 'placed' });
    expect((await api.getOrder(order.id!)).json().petId).toBe(pet.id);
    expect(delta(before, await inventory(api), 'placed')).toBe(3);
    expect((await api.deleteOrder(order.id!)).status).toBe(200);
    expect((await api.getOrder(order.id!)).status).toBe(404);
    expect(delta(before, await inventory(api), 'placed')).toBe(0);
  },
);

t.testWith(
  'TC-INT-002',
  'Pet lifecycle across media types, then search and delete',
  'P1',
  { requirement: 'RQ-PET-UPD', risks: ['R-05', 'R-16'] },
  async ({ api, pet }) => {
    expect((await api.updatePet({ ...pet, status: 'pending' }, { accept: XML_TYPE })).status).toBe(200);
    expect((await api.getPet(pet.id!, { accept: XML_TYPE })).status).toBe(200);
    expect((await api.updatePetWithForm(pet.id!, { name: 'flow-name', status: 'sold' })).status).toBe(200);
    expect((await api.uploadImage(pet.id!)).status).toBe(200);
    const got = (await api.getPet(pet.id!)).json();
    expect([got.name, got.status]).toEqual(['flow-name', 'sold']);
    expect((await api.findPetsByStatus('sold')).json<{ id: number }[]>()).toEqual(
      expect.arrayContaining([expect.objectContaining({ id: pet.id })]),
    );
    expect((await api.findPetsByStatus('available')).json<{ id: number }[]>()).not.toEqual(
      expect.arrayContaining([expect.objectContaining({ id: pet.id })]),
    );
    expect((await api.deletePet(pet.id!)).status).toBe(200);
    expect((await api.getPet(pet.id!)).status).toBe(404);
  },
);

t.testWith(
  'TC-INT-003',
  'User lifecycle: create → login → update → delete → 404',
  'P0',
  { requirement: 'RQ-USR-UPD', risks: ['R-01', 'R-09'] },
  async ({ api, user }) => {
    expect((await api.getUser(user.username)).json().username).toBe(user.username);
    expect((await api.login(user.username, user.password)).status).toBe(200);
    expect((await api.logout()).status).toBe(200);
    expect((await api.updateUser(user.username, { ...user, firstName: 'Flow' })).status).toBe(200);
    expect((await api.getUser(user.username)).json().firstName).toBe('Flow');
    expect((await api.deleteUser(user.username)).status).toBe(200);
    expect((await api.getUser(user.username)).status).toBe(404);
  },
);

t.testWith(
  'TC-INT-004',
  'Batch of 3 users: update one, delete one, third intact',
  'P1',
  { requirement: 'RQ-USR-LST', risks: ['R-05'] },
  async ({ api, ids, cleanup }) => {
    const users = [0, 1, 2].map(() => makeUser(ids.username(), { id: ids.next() }));
    for (const u of users) cleanup(() => api.deleteUser(u.username));
    expect((await api.createUsersWithList(users)).status).toBe(200);
    const [updated, deleted, intact] = users as [(typeof users)[0], (typeof users)[0], (typeof users)[0]];
    expect((await api.updateUser(updated.username, { ...updated, lastName: 'Changed' })).status).toBe(200);
    expect((await api.deleteUser(deleted.username)).status).toBe(200);
    expect((await api.getUser(updated.username)).json().lastName).toBe('Changed');
    expect((await api.getUser(deleted.username)).status).toBe(404);
    expect((await api.getUser(intact.username)).json()).toEqual(intact);
  },
);

t.testWith(
  'TC-INT-005',
  'Two orders for one pet are independent',
  'P2',
  { requirement: 'RQ-ORD-DEL', risks: ['R-09'] },
  async ({ api, pet, orderFactory }) => {
    const first = await orderFactory({ petId: pet.id!, quantity: 1 });
    const second = await orderFactory({ petId: pet.id!, quantity: 2 });
    expect((await api.deleteOrder(first.id!)).status).toBe(200);
    expect((await api.getOrder(first.id!)).status).toBe(404);
    expect((await api.getOrder(second.id!)).json().quantity).toBe(2);
  },
);

t.testWith(
  'TC-INT-006',
  'Search follows status updates (new in, old out)',
  'P1',
  { requirement: 'RQ-PET-FBS', risks: ['R-14'] },
  async ({ api, pet }) => {
    const ids = (r: { json: <T>() => T }) => r.json<{ id: number }[]>().map((p) => p.id);
    expect(ids(await api.findPetsByStatus('available'))).toContain(pet.id);
    expect((await api.updatePet({ ...pet, status: 'pending' })).status).toBe(200);
    expect(ids(await api.findPetsByStatus('pending'))).toContain(pet.id);
    expect(ids(await api.findPetsByStatus('available'))).not.toContain(pet.id);
  },
);

t.test(
  'TC-INT-007',
  'Inventory after five mixed orders equals the sum of the deltas',
  'P1',
  async ({ api, pet, orderFactory }) => {
    const before = await inventory(api);
    const plan: [string, number][] = [
      ['placed', 1],
      ['placed', 2],
      ['approved', 3],
      ['delivered', 4],
      ['approved', 5],
    ];
    const orders = [];
    for (const [s, q] of plan) orders.push(await orderFactory({ petId: pet.id!, quantity: q, status: s }));
    const after = await inventory(api);
    for (const s of new Set(plan.map(([s]) => s)))
      expect(delta(before, after, s)).toBe(plan.filter(([x]) => x === s).reduce((n, [, q]) => n + q, 0));
    for (const o of orders.filter((_, i) => i % 2 === 0)) await api.deleteOrder(o.id!);
    const after2 = await inventory(api);
    const deleted = orders.filter((_, i) => i % 2 === 0).reduce((n, o) => n + o.quantity, 0);
    const total = (inv: Record<string, number>) => Object.values(inv).reduce((a, b) => a + b, 0);
    expect(total(after2) - total(before)).toBe(plan.reduce((n, [, q]) => n + q, 0) - deleted);
  },
);

t.testWith(
  'TC-INT-008',
  'Renaming a user keeps the data attached to the new name (I-2)',
  'P3',
  { requirement: 'RQ-USR-UPD', risks: ['R-20'] },
  async ({ api, user, ids, cleanup }) => {
    const newName = ids.username('renamed');
    cleanup(() => api.deleteUser(newName));
    expect(
      (await api.updateUser(user.username, { ...user, username: newName, phone: '+1-555-9999' })).status,
    ).toBe(200);
    expect((await api.getUser(user.username)).status).toBe(404);
    const renamed = (await api.getUser(newName)).json();
    expect([renamed.email, renamed.phone]).toEqual([user.email, '+1-555-9999']);
  },
);
