# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/user/user.spec.ts >> TC-USR-CRT-006 >> Password is write-only: not echoed in the response
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).not.toHaveProperty(path)

Expected path: not "password"

Received value: "S3cret!"
```

# Test source

```ts
  2   | import type { ApiResponse, PetstoreClient } from '../../../src/qa/client.js';
  3   | import { makeUser, xmlBody, type User } from '../../../src/qa/models.js';
  4   | import { cases, expect } from '../../../src/qa/test.js';
  5   | 
  6   | const MISSING_USER = 'no_such_user_zzz';
  7   | const SPECIAL = ['кот', 'sp ace', 'a/b', 'quote\'and"double'];
  8   | 
  9   | /** Create a user, register its deletion, return the response. */
  10  | const create = async (
  11  |   api: PetstoreClient,
  12  |   cleanup: (fn: () => Promise<unknown>) => void,
  13  |   user: Record<string, unknown>,
  14  | ): Promise<ApiResponse> => {
  15  |   cleanup(() => api.deleteUser(user.username as string));
  16  |   const r = await api.createUser(user);
  17  |   expect(r.status).toBe(200);
  18  |   return r;
  19  | };
  20  | 
  21  | // ----------------------------------------------------------------------------- createUser
  22  | const c = cases({ level: 'L2', requirement: 'RQ-USR-CRT', risks: ['R-01'] });
  23  | 
  24  | c.test(
  25  |   'TC-USR-CRT-001',
  26  |   'Create a valid user: 200, conforms, retrievable',
  27  |   'P0',
  28  |   async ({ api, ids, cleanup }) => {
  29  |     const user = makeUser(ids.username(), {
  30  |       id: ids.next(),
  31  |       firstName: 'Ada',
  32  |       lastName: 'Lovelace',
  33  |       userStatus: 7,
  34  |     });
  35  |     assertConforms(await create(api, cleanup, user), 'post', '/user');
  36  |     expect((await api.getUser(user.username)).json()).toEqual(user);
  37  |   },
  38  | );
  39  | 
  40  | c.testWith(
  41  |   'TC-USR-CRT-002',
  42  |   'Create a user with an XML body',
  43  |   'P1',
  44  |   { risks: ['R-16'] },
  45  |   async ({ api, ids, cleanup }) => {
  46  |     const user = makeUser(ids.username(), { id: ids.next() });
  47  |     cleanup(() => api.deleteUser(user.username));
  48  |     expect((await api.createUser(xmlBody('User', user), { contentType: XML_TYPE })).status).toBe(200);
  49  |     expect((await api.getUser(user.username)).json().lastName).toBe(user.lastName);
  50  |   },
  51  | );
  52  | 
  53  | for (const [label, name] of [
  54  |   ['unicode', SPECIAL[0]],
  55  |   ['space', SPECIAL[1]],
  56  |   ['slash', SPECIAL[2]],
  57  |   ['quotes', SPECIAL[3]],
  58  | ] as const) {
  59  |   c.testWith(
  60  |     'TC-USR-CRT-003',
  61  |     'Usernames with unicode, spaces, slashes, quotes work',
  62  |     'P2',
  63  |     { param: label },
  64  |     async ({ api, ids, cleanup }) => {
  65  |       const user = makeUser(`qa_${ids.username()}_${name}`, { id: ids.next() });
  66  |       await create(api, cleanup, user);
  67  |       const got = await api.getUser(user.username);
  68  |       expect(got.status).toBe(200);
  69  |       expect(got.json().username).toBe(user.username);
  70  |     },
  71  |   );
  72  | }
  73  | 
  74  | c.test(
  75  |   'TC-USR-CRT-004',
  76  |   '300-character username is accepted and retrievable',
  77  |   'P3',
  78  |   async ({ api, ids, cleanup }) => {
  79  |     const user = makeUser(`${ids.username()}_${'x'.repeat(300)}`, { id: ids.next() });
  80  |     await create(api, cleanup, user);
  81  |     expect((await api.getUser(user.username)).status).toBe(200);
  82  |   },
  83  | );
  84  | 
  85  | c.test(
  86  |   'TC-USR-CRT-005',
  87  |   'User without id gets a server-assigned id and is retrievable',
  88  |   'P3',
  89  |   async ({ api, ids, cleanup }) => {
  90  |     const r = await create(api, cleanup, makeUser(ids.username()));
  91  |     expect(Number.isInteger(r.json().id)).toBe(true);
  92  |   },
  93  | );
  94  | 
  95  | c.testWith(
  96  |   'TC-USR-CRT-006',
  97  |   'Password is write-only: not echoed in the response',
  98  |   'P1',
  99  |   { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  100 |   async ({ api, ids, cleanup }) => {
  101 |     const r = await create(api, cleanup, makeUser(ids.username(), { password: 'S3cret!' }));
> 102 |     expect(r.json()).not.toHaveProperty('password');
      |                          ^ Error: expect(received).not.toHaveProperty(path)
  103 |   },
  104 | );
  105 | 
  106 | // ----------------------------------------------------------------------------- createWithList
  107 | const l = cases({ level: 'L2', requirement: 'RQ-USR-LST', risks: ['R-01'] });
  108 | 
  109 | l.test(
  110 |   'TC-USR-LST-001',
  111 |   'Create a list of users: each one is retrievable',
  112 |   'P0',
  113 |   async ({ api, ids, cleanup }) => {
  114 |     const users = [0, 1, 2].map(() => makeUser(ids.username(), { id: ids.next() }));
  115 |     for (const u of users) cleanup(() => api.deleteUser(u.username));
  116 |     expect((await api.createUsersWithList(users)).status).toBe(200);
  117 |     for (const u of users) expect((await api.getUser(u.username)).json()).toEqual(u);
  118 |   },
  119 | );
  120 | 
  121 | l.testWith(
  122 |   'TC-USR-LST-002',
  123 |   'Empty list is rejected with 4xx (I-9)',
  124 |   'P2',
  125 |   { negative: true, risks: ['R-07'] },
  126 |   async ({ api }) => {
  127 |     const r = await api.createUsersWithList([]);
  128 |     expect(r.status).toBeGreaterThanOrEqual(400);
  129 |     expect(r.status).toBeLessThan(500);
  130 |   },
  131 | );
  132 | 
  133 | l.testWith(
  134 |   'TC-USR-LST-003',
  135 |   'Object instead of array → 400',
  136 |   'P1',
  137 |   { negative: true, risks: ['R-07'] },
  138 |   async ({ api, ids }) => {
  139 |     expect((await api.createUsersWithList(makeUser(ids.username()))).status).toBe(400);
  140 |   },
  141 | );
  142 | 
  143 | l.testWith(
  144 |   'TC-USR-LST-004',
  145 |   'Passwords are not echoed in the response',
  146 |   'P2',
  147 |   { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  148 |   async ({ api, ids, cleanup }) => {
  149 |     const users = [0, 1].map(() => makeUser(ids.username(), { id: ids.next() }));
  150 |     for (const u of users) cleanup(() => api.deleteUser(u.username));
  151 |     const r = await api.createUsersWithList(users);
  152 |     expect(r.status).toBe(200);
  153 |     for (const u of r.json<User[]>()) expect(u).not.toHaveProperty('password');
  154 |   },
  155 | );
  156 | 
  157 | // ----------------------------------------------------------------------------- login / logout
  158 | const li = cases({ level: 'L2', requirement: 'RQ-USR-LOG', risks: ['R-03'] });
  159 | 
  160 | li.test(
  161 |   'TC-USR-LOG-001',
  162 |   'login with valid credentials: 200, X-Rate-Limit, string body',
  163 |   'P0',
  164 |   async ({ api, user }) => {
  165 |     const r = await api.login(user.username, user.password);
  166 |     expect(r.status).toBe(200);
  167 |     expect(r.headers.get('X-Rate-Limit') ?? '').toMatch(/^\d+$/);
  168 |     expect(r.body).toContain('Logged in user session');
  169 |   },
  170 | );
  171 | 
  172 | const noSession = (r: ApiResponse) => {
  173 |   expect(r.status).toBe(400);
  174 |   expect(r.headers.has('X-Expires-After')).toBe(false);
  175 | };
  176 | li.testWith(
  177 |   'TC-USR-LOG-002',
  178 |   'login with a wrong password → 400, no session',
  179 |   'P0',
  180 |   { requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
  181 |   async ({ api, user }) => {
  182 |     noSession(await api.login(user.username, 'definitely-wrong'));
  183 |   },
  184 | );
  185 | li.testWith(
  186 |   'TC-USR-LOG-003',
  187 |   'login with an unknown user → 400',
  188 |   'P0',
  189 |   { requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
  190 |   async ({ api }) => {
  191 |     noSession(await api.login('no_such_user_zzz', 'whatever'));
  192 |   },
  193 | );
  194 | for (const [label, creds] of [
  195 |   ['none', []],
  196 |   ['username-only', ['somebody']],
  197 | ] as [string, string[]][]) {
  198 |   li.testWith(
  199 |     'TC-USR-LOG-004',
  200 |     'login without username/password → 400',
  201 |     'P0',
  202 |     { param: label, requirement: 'RQ-SEC-AUTHN', negative: true, security: true, known: ['DEF-002'] },
```