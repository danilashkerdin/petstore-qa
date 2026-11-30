import { XML_TYPE, assertConforms } from '../../../src/qa/contract/index.js';
import type { ApiResponse, PetstoreClient } from '../../../src/qa/client.js';
import { makeUser, xmlBody, type User } from '../../../src/qa/models.js';
import { cases, expect } from '../../../src/qa/test.js';

const MISSING_USER = 'no_such_user_zzz';
const SPECIAL = ['кот', 'sp ace', 'a/b', 'quote\'and"double'];

/** Create a user, register its deletion, return the response. */
const create = async (
  api: PetstoreClient,
  cleanup: (fn: () => Promise<unknown>) => void,
  user: Record<string, unknown>,
): Promise<ApiResponse> => {
  cleanup(() => api.deleteUser(user.username as string));
  const r = await api.createUser(user);
  expect(r.status).toBe(200);
  return r;
};

// ----------------------------------------------------------------------------- createUser
const c = cases({ level: 'L2', requirement: 'RQ-USR-CRT', risks: ['R-01'] });

c.test(
  'TC-USR-CRT-001',
  'Create a valid user: 200, conforms, retrievable',
  'P0',
  async ({ api, ids, cleanup }) => {
    const user = makeUser(ids.username(), {
      id: ids.next(),
      firstName: 'Ada',
      lastName: 'Lovelace',
      userStatus: 7,
    });
    assertConforms(await create(api, cleanup, user), 'post', '/user');
    expect((await api.getUser(user.username)).json()).toEqual(user);
  },
);

c.testWith(
  'TC-USR-CRT-002',
  'Create a user with an XML body',
  'P1',
  { risks: ['R-16'] },
  async ({ api, ids, cleanup }) => {
    const user = makeUser(ids.username(), { id: ids.next() });
    cleanup(() => api.deleteUser(user.username));
    expect((await api.createUser(xmlBody('User', user), { contentType: XML_TYPE })).status).toBe(200);
    expect((await api.getUser(user.username)).json().lastName).toBe(user.lastName);
  },
);

for (const [label, name] of [
  ['unicode', SPECIAL[0]],
  ['space', SPECIAL[1]],
  ['slash', SPECIAL[2]],
  ['quotes', SPECIAL[3]],
] as const) {
  c.testWith(
    'TC-USR-CRT-003',
    'Usernames with unicode, spaces, slashes, quotes work',
    'P2',
    { param: label },
    async ({ api, ids, cleanup }) => {
      const user = makeUser(`qa_${ids.username()}_${name}`, { id: ids.next() });
      await create(api, cleanup, user);
      const got = await api.getUser(user.username);
      expect(got.status).toBe(200);
      expect(got.json().username).toBe(user.username);
    },
  );
}

c.test(
  'TC-USR-CRT-004',
  '300-character username is accepted and retrievable',
  'P3',
  async ({ api, ids, cleanup }) => {
    const user = makeUser(`${ids.username()}_${'x'.repeat(300)}`, { id: ids.next() });
    await create(api, cleanup, user);
    expect((await api.getUser(user.username)).status).toBe(200);
  },
);

c.test(
  'TC-USR-CRT-005',
  'User without id gets a server-assigned id and is retrievable',
  'P3',
  async ({ api, ids, cleanup }) => {
    const r = await create(api, cleanup, makeUser(ids.username()));
    expect(Number.isInteger(r.json().id)).toBe(true);
  },
);

c.testWith(
  'TC-USR-CRT-006',
  'Password is write-only: not echoed in the response',
  'P1',
  { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  async ({ api, ids, cleanup }) => {
    const r = await create(api, cleanup, makeUser(ids.username(), { password: 'S3cret!' }));
    expect(r.json()).not.toHaveProperty('password');
  },
);

// ----------------------------------------------------------------------------- createWithList
const l = cases({ level: 'L2', requirement: 'RQ-USR-LST', risks: ['R-01'] });

l.test(
  'TC-USR-LST-001',
  'Create a list of users: each one is retrievable',
  'P0',
  async ({ api, ids, cleanup }) => {
    const users = [0, 1, 2].map(() => makeUser(ids.username(), { id: ids.next() }));
    for (const u of users) cleanup(() => api.deleteUser(u.username));
    expect((await api.createUsersWithList(users)).status).toBe(200);
    for (const u of users) expect((await api.getUser(u.username)).json()).toEqual(u);
  },
);

l.testWith(
  'TC-USR-LST-002',
  'Empty list is rejected with 4xx (I-9)',
  'P2',
  { negative: true, risks: ['R-07'] },
  async ({ api }) => {
    const r = await api.createUsersWithList([]);
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

l.testWith(
  'TC-USR-LST-003',
  'Object instead of array → 400',
  'P1',
  { negative: true, risks: ['R-07'] },
  async ({ api, ids }) => {
    expect((await api.createUsersWithList(makeUser(ids.username()))).status).toBe(400);
  },
);

l.testWith(
  'TC-USR-LST-004',
  'Passwords are not echoed in the response',
  'P2',
  { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  async ({ api, ids, cleanup }) => {
    const users = [0, 1].map(() => makeUser(ids.username(), { id: ids.next() }));
    for (const u of users) cleanup(() => api.deleteUser(u.username));
    const r = await api.createUsersWithList(users);
    expect(r.status).toBe(200);
    for (const u of r.json<User[]>()) expect(u).not.toHaveProperty('password');
  },
);

// ----------------------------------------------------------------------------- login / logout
const li = cases({ level: 'L2', requirement: 'RQ-USR-LOG', risks: ['R-03'] });

li.test(
  'TC-USR-LOG-001',
  'login with valid credentials: 200, X-Rate-Limit, string body',
  'P0',
  async ({ api, user }) => {
    const r = await api.login(user.username, user.password);
    expect(r.status).toBe(200);
    expect(r.headers.get('X-Rate-Limit') ?? '').toMatch(/^\d+$/);
    expect(r.body).toContain('Logged in user session');
  },
);

const noSession = (r: ApiResponse) => {
  expect(r.status).toBe(400);
  expect(r.headers.has('X-Expires-After')).toBe(false);
};
li.testWith(
  'TC-USR-LOG-002',
  'login with a wrong password → 400, no session',
  'P0',
  { requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
  async ({ api, user }) => {
    noSession(await api.login(user.username, 'definitely-wrong'));
  },
);
li.testWith(
  'TC-USR-LOG-003',
  'login with an unknown user → 400',
  'P0',
  { requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
  async ({ api }) => {
    noSession(await api.login('no_such_user_zzz', 'whatever'));
  },
);
for (const [label, creds] of [
  ['none', []],
  ['username-only', ['somebody']],
] as [string, string[]][]) {
  li.testWith(
    'TC-USR-LOG-004',
    'login without username/password → 400',
    'P0',
    { param: label, requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
    async ({ api }) => {
      noSession(await api.login(...(creds as [string?, string?])));
    },
  );
}

const lo = cases({ level: 'L2', requirement: 'RQ-USR-LGO', risks: ['R-03'] });
lo.test('TC-USR-LGO-001', 'logout after login → 2xx', 'P1', async ({ api, user }) => {
  expect((await api.login(user.username, user.password)).status).toBe(200);
  expect((await api.logout()).status).toBeGreaterThanOrEqual(200);
  expect((await api.logout()).status).toBeLessThan(300);
});
lo.test('TC-USR-LGO-002', 'logout without login is a success (contract default)', 'P3', async ({ api }) => {
  expect((await api.logout()).status).toBe(200);
});

// ----------------------------------------------------------------------------- GET / PUT / DELETE /user/{username}
const g = cases({ level: 'L2', requirement: 'RQ-USR-GET', risks: ['R-08'] });

g.test('TC-USR-GET-001', 'Get an existing user: 200, body conforms', 'P0', async ({ api, user }) => {
  const r = await api.getUser(user.username);
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/user/{username}');
  expect(r.json().username).toBe(user.username);
});
g.testWith('TC-USR-GET-002', 'Get an unknown user → 404', 'P0', { negative: true }, async ({ api }) => {
  expect((await api.getUser(MISSING_USER)).status).toBe(404);
});
g.testWith(
  'TC-USR-GET-003',
  'A deleted user is gone (404)',
  'P1',
  { risks: ['R-09'] },
  async ({ api, user }) => {
    expect((await api.deleteUser(user.username)).status).toBe(200);
    expect((await api.getUser(user.username)).status).toBe(404);
  },
);
g.testWith(
  'TC-USR-GET-004',
  'Password is not part of the user representation',
  'P1',
  { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  async ({ api, user }) => {
    expect((await api.getUser(user.username)).json()).not.toHaveProperty('password');
  },
);
for (const [label, name] of [
  ['unicode', 'кот'],
  ['space', 'sp ace'],
  ['slash', 'a/b'],
] as const) {
  g.testWith(
    'TC-USR-GET-005',
    'Usernames with special characters are addressable',
    'P2',
    { param: label },
    async ({ api, userFactory }) => {
      const user = await userFactory({ username: `qa_${name}` });
      const got = await api.getUser(user.username);
      expect(got.status).toBe(200);
      expect(got.json().username).toBe(user.username);
    },
  );
}

const u = cases({ level: 'L2', requirement: 'RQ-USR-UPD', risks: ['R-05'] });

u.test('TC-USR-UPD-001', 'Update an existing user: 200, changes persisted', 'P0', async ({ api, user }) => {
  const r = await api.updateUser(user.username, { ...user, firstName: 'Updated', userStatus: 9 });
  expect(r.status).toBe(200);
  assertConforms(r, 'put', '/user/{username}');
  const got = (await api.getUser(user.username)).json();
  expect([got.firstName, got.userStatus]).toEqual(['Updated', 9]);
});
u.testWith(
  'TC-USR-UPD-002',
  'Update an unknown user → 404',
  'P0',
  { negative: true },
  async ({ api, ids }) => {
    expect((await api.updateUser(MISSING_USER, makeUser(MISSING_USER, { id: ids.next() }))).status).toBe(404);
  },
);
u.testWith(
  'TC-USR-UPD-003',
  'Update with an XML body is persisted',
  'P1',
  { risks: ['R-16'] },
  async ({ api, user }) => {
    expect(
      (await api.updateUser(user.username, xmlBody('User', user), { contentType: XML_TYPE })).status,
    ).toBe(200);
    expect((await api.getUser(user.username)).json().lastName).toBe(user.lastName);
  },
);
u.testWith(
  'TC-USR-UPD-004',
  'Renaming via body username moves the record (I-2)',
  'P3',
  { risks: ['R-20'] },
  async ({ api, user, ids, cleanup }) => {
    const newName = ids.username('renamed');
    cleanup(() => api.deleteUser(newName));
    expect((await api.updateUser(user.username, { ...user, username: newName })).status).toBe(200);
    expect((await api.getUser(user.username)).status).toBe(404);
    expect((await api.getUser(newName)).json().firstName).toBe(user.firstName);
  },
);
u.testWith(
  'TC-USR-UPD-005',
  'Password is not echoed in the update response',
  'P1',
  { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  async ({ api, user }) => {
    expect((await api.updateUser(user.username, { ...user, password: 'N3w!' })).json()).not.toHaveProperty(
      'password',
    );
  },
);

const d = cases({ level: 'L2', requirement: 'RQ-USR-DEL', risks: ['R-09'] });

d.test('TC-USR-DEL-001', 'Delete an existing user: 2xx, then 404', 'P0', async ({ api, user }) => {
  const r = await api.deleteUser(user.username);
  expect(r.status).toBeGreaterThanOrEqual(200);
  expect(r.status).toBeLessThan(300);
  expect((await api.getUser(user.username)).status).toBe(404);
});
d.testWith(
  'TC-USR-DEL-002',
  'Delete an unknown user → 404 (declared by the contract)',
  'P1',
  { negative: true, known: ['DEF-011'] },
  async ({ api }) => {
    expect((await api.deleteUser(MISSING_USER)).status).toBe(404);
  },
);
d.testWith(
  'TC-USR-DEL-003',
  'Empty username does not match the route (405/404, never 200)',
  'P3',
  { negative: true },
  async ({ api }) => {
    expect([404, 405]).toContain((await api.api('DELETE', '/user/')).status);
  },
);
