import { makePet } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

/** Contract: pet operations require ``petstore_auth``, inventory requires ``api_key``, user management
 * is "only for the logged in user". Without valid credentials such calls must be rejected with 401/403
 * and must not change state. */
const t = cases({
  level: 'L2',
  requirement: 'RQ-SEC-AUTHZ',
  risks: ['R-04'],
  security: true,
  known: ['DEF-003'],
});

const UNAUTHORIZED = [401, 403];
const GARBAGE_BEARER = { Authorization: 'Bearer eyJhbGciOiJIUzI1NiJ9.garbage.signature' };
const GARBAGE_KEY = { api_key: 'not-a-real-key' };

t.test('TC-SEC-AUTHZ-001', 'getPetById without credentials → 401/403', 'P0', async ({ api, pet }) => {
  expect(UNAUTHORIZED).toContain((await api.getPet(pet.id!)).status);
});

t.test(
  'TC-SEC-AUTHZ-002',
  'addPet without OAuth token → 401/403 and nothing is created',
  'P0',
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    const r = await api.addPet(makePet(id, { name: 'unauthorized' }));
    expect(UNAUTHORIZED).toContain(r.status);
    expect((await api.getPet(id)).status).toBe(404);
  },
);

t.test('TC-SEC-AUTHZ-003', 'getInventory without api_key → 401/403', 'P0', async ({ api }) => {
  expect(UNAUTHORIZED).toContain((await api.getInventory()).status);
});

t.test('TC-SEC-AUTHZ-004', 'getInventory with an invalid api_key → 401/403', 'P0', async ({ api }) => {
  expect(UNAUTHORIZED).toContain((await api.getInventory({ headers: GARBAGE_KEY })).status);
});

t.test(
  'TC-SEC-AUTHZ-005',
  'createUser without a logged-in session → 401/403',
  'P0',
  async ({ api, ids, cleanup }) => {
    const username = ids.username();
    cleanup(() => api.deleteUser(username));
    const r = await api.createUser({ username });
    expect(UNAUTHORIZED).toContain(r.status);
    expect((await api.getUser(username)).status).toBe(404);
  },
);

t.test(
  'TC-SEC-AUTHZ-006',
  'DELETE /user/{name} without a session → 401/403, user stays',
  'P0',
  async ({ api, user }) => {
    expect(UNAUTHORIZED).toContain((await api.deleteUser(user.username)).status);
    expect((await api.getUser(user.username)).status).toBe(200);
  },
);

t.test(
  'TC-SEC-AUTHZ-007',
  'A garbage Bearer token is rejected like no token',
  'P0',
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    expect(UNAUTHORIZED).toContain(
      (await api.addPet(makePet(id, { name: 'garbage-token' }), { headers: GARBAGE_BEARER })).status,
    );
  },
);
