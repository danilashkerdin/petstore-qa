# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/user/user.spec.ts >> TC-USR-GET-004 >> Password is not part of the user representation
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).not.toHaveProperty(path)

Expected path: not "password"

Received value: "correct-horse-battery-staple"
```

# Test source

```ts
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
> 247 |     expect((await api.getUser(user.username)).json()).not.toHaveProperty('password');
      |                                                           ^ Error: expect(received).not.toHaveProperty(path)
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
  274 |   assertConforms(r, 'put', '/user/{username}');
  275 |   const got = (await api.getUser(user.username)).json();
  276 |   expect([got.firstName, got.userStatus]).toEqual(['Updated', 9]);
  277 | });
  278 | u.testWith(
  279 |   'TC-USR-UPD-002',
  280 |   'Update an unknown user → 404',
  281 |   'P0',
  282 |   { negative: true },
  283 |   async ({ api, ids }) => {
  284 |     expect((await api.updateUser(MISSING_USER, makeUser(MISSING_USER, { id: ids.next() }))).status).toBe(404);
  285 |   },
  286 | );
  287 | u.testWith(
  288 |   'TC-USR-UPD-003',
  289 |   'Update with an XML body is persisted',
  290 |   'P1',
  291 |   { risks: ['R-16'] },
  292 |   async ({ api, user }) => {
  293 |     expect(
  294 |       (await api.updateUser(user.username, xmlBody('User', user), { contentType: XML_TYPE })).status,
  295 |     ).toBe(200);
  296 |     expect((await api.getUser(user.username)).json().lastName).toBe(user.lastName);
  297 |   },
  298 | );
  299 | u.testWith(
  300 |   'TC-USR-UPD-004',
  301 |   'Renaming via body username moves the record (I-2)',
  302 |   'P3',
  303 |   { risks: ['R-20'] },
  304 |   async ({ api, user, ids, cleanup }) => {
  305 |     const newName = ids.username('renamed');
  306 |     cleanup(() => api.deleteUser(newName));
  307 |     expect((await api.updateUser(user.username, { ...user, username: newName })).status).toBe(200);
  308 |     expect((await api.getUser(user.username)).status).toBe(404);
  309 |     expect((await api.getUser(newName)).json().firstName).toBe(user.firstName);
  310 |   },
  311 | );
  312 | u.testWith(
  313 |   'TC-USR-UPD-005',
  314 |   'Password is not echoed in the update response',
  315 |   'P1',
  316 |   { requirement: 'RQ-SEC-DATA', risks: ['R-12'], security: true, known: ['DEF-015'] },
  317 |   async ({ api, user }) => {
  318 |     expect((await api.updateUser(user.username, { ...user, password: 'N3w!' })).json()).not.toHaveProperty(
  319 |       'password',
  320 |     );
  321 |   },
  322 | );
  323 | 
  324 | const d = cases({ level: 'L2', requirement: 'RQ-USR-DEL', risks: ['R-09'] });
  325 | 
  326 | d.test('TC-USR-DEL-001', 'Delete an existing user: 2xx, then 404', 'P0', async ({ api, user }) => {
  327 |   const r = await api.deleteUser(user.username);
  328 |   expect(r.status).toBeGreaterThanOrEqual(200);
  329 |   expect(r.status).toBeLessThan(300);
  330 |   expect((await api.getUser(user.username)).status).toBe(404);
  331 | });
  332 | d.testWith(
  333 |   'TC-USR-DEL-002',
  334 |   'Delete an unknown user → 404 (declared by the contract)',
  335 |   'P1',
  336 |   { negative: true, known: ['DEF-011'] },
  337 |   async ({ api }) => {
  338 |     expect((await api.deleteUser(MISSING_USER)).status).toBe(404);
  339 |   },
  340 | );
  341 | d.testWith(
  342 |   'TC-USR-DEL-003',
  343 |   'Empty username does not match the route (405/404, never 200)',
  344 |   'P3',
  345 |   { negative: true },
  346 |   async ({ api }) => {
  347 |     expect([404, 405]).toContain((await api.api('DELETE', '/user/')).status);
```