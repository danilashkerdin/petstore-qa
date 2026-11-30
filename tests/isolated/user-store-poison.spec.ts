import { makeUser } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';
import type { PetstoreClient } from '../../src/qa/client.js';

/** Poison (DEF-001, blocker): a user without ``username`` must be rejected and must not break the user
 * store. If accepted, every ``/user/*`` operation answers 500 until the container restarts — hence
 * these cases run only on a throw-away container. */
const t = cases({
  level: 'L2',
  requirement: 'RQ-STATE-INT',
  risks: ['R-01'],
  poison: true,
  known: ['DEF-001'],
});

const storeWorks = async (api: PetstoreClient, username: string): Promise<void> => {
  expect((await api.getUser(username)).status).toBe(200);
};

t.testWith(
  'TC-PSN-002',
  'Nameless user must not break other users (no cascade)',
  'P0',
  {},
  async ({ api, user }) => {
    await api.createUser({ id: 2, firstName: 'NoUsername' });
    await storeWorks(api, user.username);
    expect((await api.createUser(makeUser('qa_after_poison'))).status).toBe(200);
    expect((await api.getUser('qa_after_poison')).status).toBe(200);
  },
);

t.testWith(
  'TC-PSN-001',
  'createUser without username is rejected (4xx)',
  'P0',
  { negative: true },
  async ({ api }) => {
    const r = await api.createUser({ id: 1, firstName: 'NoUsername' });
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

t.testWith(
  'TC-PSN-003',
  'createWithList with an element without username is rejected',
  'P0',
  { negative: true },
  async ({ api }) => {
    const r = await api.createUsersWithList([{ id: 3, firstName: 'X' }]);
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

t.testWith(
  'TC-PSN-004',
  'updateUser with a body without username is rejected',
  'P0',
  { negative: true },
  async ({ api, user }) => {
    const r = await api.updateUser(user.username, { id: user.id, firstName: 'NoUsername' });
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

t.testWith(
  'TC-PSN-005',
  'username: null is rejected like a missing username',
  'P0',
  { negative: true },
  async ({ api }) => {
    const r = await api.createUser({ id: 4, username: null, firstName: 'Null' });
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);
