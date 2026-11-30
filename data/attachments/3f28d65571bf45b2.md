# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/user/user.spec.ts >> TC-USR-LOG-004 [username-only] >> login without username/password → 400
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 400
Received: 200
```

# Test source

```ts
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
  102 |     expect(r.json()).not.toHaveProperty('password');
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
> 173 |   expect(r.status).toBe(400);
      |                    ^ Error: expect(received).toBe(expected) // Object.is equality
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
  203 |     async ({ api }) => {
  204 |       noSession(await api.login(...(creds as [string?, string?])));
  205 |     },
  206 |   );
  207 | }
  208 | 
  209 | const lo = cases({ level: 'L2', requirement: 'RQ-USR-LGO', risks: ['R-03'] });
  210 | lo.test('TC-USR-LGO-001', 'logout after login → 2xx', 'P1', async ({ api, user }) => {
  211 |   expect((await api.login(user.username, user.password)).status).toBe(200);
  212 |   expect((await api.logout()).status).toBeGreaterThanOrEqual(200);
  213 |   expect((await api.logout()).status).toBeLessThan(300);
  214 | });
  215 | lo.test('TC-USR-LGO-002', 'logout without login is a success (contract default)', 'P3', async ({ api }) => {
  216 |   expect((await api.logout()).status).toBe(200);
  217 | });
  218 | 
  219 | // ----------------------------------------------------------------------------- GET / PUT / DELETE /user/{username}
  220 | const g = cases({ level: 'L2', requirement: 'RQ-USR-GET', risks: ['R-08'] });
  221 | 
  222 | g.test('TC-USR-GET-001', 'Get an existing user: 200, body conforms', 'P0', async ({ api, user }) => {
  223 |   const r = await api.getUser(user.username);
  224 |   expect(r.status).toBe(200);
  225 |   assertConforms(r, 'get', '/user/{username}');
  226 |   expect(r.json().username).toBe(user.username);
  227 | });
  228 | g.testWith('TC-USR-GET-002', 'Get an unknown user → 404', 'P0', { negative: true }, async ({ api }) => {
  229 |   expect((await api.getUser(MISSING_USER)).status).toBe(404);
  230 | });
  231 | g.testWith(
  232 |   'TC-USR-GET-003',
  233 |   'A deleted user is gone (404)',
  234 |   'P1',
  235 |   { risks: ['R-09'] },
  236 |   async ({ api, user }) => {
  237 |     expect((await api.deleteUser(user.username)).status).toBe(200);
  238 |     expect((await api.getUser(user.username)).status).toBe(404);
  239 |   },
  240 | );
  241 | g.testWith(
  242 |   'TC-USR-GET-004',
  243 |   'Password is not part of the user representation',
  244 |   'P1',
  245 |   { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  246 |   async ({ api, user }) => {
  247 |     expect((await api.getUser(user.username)).json()).not.toHaveProperty('password');
  248 |   },
  249 | );
  250 | for (const [label, name] of [
  251 |   ['unicode', 'кот'],
  252 |   ['space', 'sp ace'],
  253 |   ['slash', 'a/b'],
  254 | ] as const) {
  255 |   g.testWith(
  256 |     'TC-USR-GET-005',
  257 |     'Usernames with special characters are addressable',
  258 |     'P2',
  259 |     { param: label },
  260 |     async ({ api, userFactory }) => {
  261 |       const user = await userFactory({ username: `qa_${name}` });
  262 |       const got = await api.getUser(user.username);
  263 |       expect(got.status).toBe(200);
  264 |       expect(got.json().username).toBe(user.username);
  265 |     },
  266 |   );
  267 | }
  268 | 
  269 | const u = cases({ level: 'L2', requirement: 'RQ-USR-UPD', risks: ['R-05'] });
  270 | 
  271 | u.test('TC-USR-UPD-001', 'Update an existing user: 200, changes persisted', 'P0', async ({ api, user }) => {
  272 |   const r = await api.updateUser(user.username, { ...user, firstName: 'Updated', userStatus: 9 });
  273 |   expect(r.status).toBe(200);
```