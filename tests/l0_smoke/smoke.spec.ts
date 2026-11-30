import {
  XML_TYPE,
  assertConforms,
  EXPECTED_SHA256,
  sha256Hex,
  specBytes,
} from '../../src/qa/contract/index.js';
import { cases, expect } from '../../src/qa/test.js';
import { xmlBody } from '../../src/qa/models.js';

const t = cases({ level: 'L0', requirement: 'RQ-PET-ADD', risks: ['R-05'] });

t.test('TC-SMOKE-001', 'Service is up and answers GET /pet/{id}', 'P0', async ({ api, pet }) => {
  const r = await api.getPet(pet.id!);
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/pet/{petId}');
  expect(r.json().id).toBe(pet.id);
});

t.testWith(
  'TC-SMOKE-002',
  'Deployed contract equals the frozen snapshot (no drift)',
  'P0',
  { requirement: 'RQ-SPEC-DRIFT', risks: ['R-10'] },
  async ({ api }) => {
    const r = await api.api('GET', '/openapi.json');
    expect(r.status).toBe(200);
    expect(sha256Hex(r.body)).toBe(sha256Hex(specBytes()));
    expect(sha256Hex(specBytes())).toBe(EXPECTED_SHA256);
  },
);

t.test(
  'TC-SMOKE-003',
  'Pet lifecycle: add → get → update → find → delete',
  'P0',
  async ({ api, pet, ids }) => {
    const updated = { ...pet, name: ids.name('updated'), status: 'sold' };
    expect((await api.updatePet(updated)).status).toBe(200);
    expect((await api.getPet(pet.id!)).json()).toEqual({ ...updated, tags: [] });
    const found = await api.findPetsByStatus('sold');
    expect(found.status).toBe(200);
    expect(found.json<{ id: number }[]>().map((p) => p.id)).toContain(pet.id);
    expect((await api.deletePet(pet.id!)).status).toBe(200);
    expect((await api.getPet(pet.id!)).status).toBe(404);
  },
);

t.testWith(
  'TC-SMOKE-004',
  'Pet in XML: XML body in, Accept: application/xml out',
  'P1',
  { risks: ['R-16'] },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    const r = await api.addPet(
      xmlBody('Pet', { id, name: ids.name('xml'), photoUrls: ['https://x/1.jpg'], status: 'pending' }),
      { contentType: XML_TYPE },
    );
    expect(r.status).toBe(200);
    const got = await api.getPet(id, { accept: XML_TYPE });
    expect(got.status).toBe(200);
    assertConforms(got, 'get', '/pet/{petId}');
  },
);

t.testWith(
  'TC-SMOKE-005',
  'Order lifecycle: place → get → delete → 404',
  'P0',
  { requirement: 'RQ-ORD-PLC', risks: ['R-09'] },
  async ({ api, pet, ids }) => {
    const id = ids.next();
    const placed = await api.placeOrder({
      id,
      petId: pet.id,
      quantity: 2,
      status: 'placed',
      complete: false,
    });
    expect(placed.status).toBe(200);
    assertConforms(placed, 'post', '/store/order');
    expect((await api.getOrder(id)).json()).toEqual(placed.json());
    expect((await api.deleteOrder(id)).status).toBe(200);
    expect((await api.getOrder(id)).status).toBe(404);
  },
);

t.testWith(
  'TC-SMOKE-006',
  'Inventory: map status → integer',
  'P0',
  { requirement: 'RQ-INV-GET', risks: ['R-02'] },
  async ({ api }) => {
    const r = await api.getInventory();
    expect(r.status).toBe(200);
    assertConforms(r, 'get', '/store/inventory');
    for (const v of Object.values(r.json())) expect(Number.isInteger(v)).toBe(true);
  },
);

t.testWith(
  'TC-SMOKE-007',
  'User lifecycle: create → get → update → delete → 404',
  'P0',
  { requirement: 'RQ-USR-CRT', risks: ['R-01', 'R-09'] },
  async ({ api, user }) => {
    expect((await api.getUser(user.username)).json().username).toBe(user.username);
    expect((await api.updateUser(user.username, { ...user, firstName: 'Updated' })).status).toBe(200);
    expect((await api.getUser(user.username)).json().firstName).toBe('Updated');
    expect((await api.deleteUser(user.username)).status).toBe(200);
    expect((await api.getUser(user.username)).status).toBe(404);
  },
);

t.testWith(
  'TC-SMOKE-008',
  'login → logout',
  'P0',
  { requirement: 'RQ-USR-LOG', risks: ['R-03'] },
  async ({ api, user }) => {
    const login = await api.login(user.username, user.password);
    expect(login.status).toBe(200);
    expect(login.headers.get('X-Rate-Limit')).toBeTruthy();
    expect((await api.logout()).status).toBe(200);
  },
);

t.testWith(
  'TC-SMOKE-009',
  'createWithList(2) → both users readable',
  'P1',
  { requirement: 'RQ-USR-LST', risks: ['R-01'] },
  async ({ api, ids, cleanup }) => {
    const users = [ids.username(), ids.username()].map((u) => ({ id: ids.next(), username: u }));
    for (const u of users) cleanup(() => api.deleteUser(u.username));
    expect((await api.createUsersWithList(users)).status).toBe(200);
    for (const u of users) expect((await api.getUser(u.username)).status).toBe(200);
  },
);

t.testWith(
  'TC-SMOKE-010',
  'uploadImage → 200 with a JSON body',
  'P1',
  { requirement: 'RQ-PET-UPL', risks: ['R-22'] },
  async ({ api, pet }) => {
    const r = await api.uploadImage(pet.id!);
    expect(r.status).toBe(200);
    expect(r.headers.get('content-type')?.startsWith('application/json')).toBe(true);
    expect(typeof r.json()).toBe('object');
  },
);
