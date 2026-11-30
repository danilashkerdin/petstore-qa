# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l1_contract/response-conformance.spec.ts >> TC-CON-011 >> login 200 carries X-Rate-Limit and RFC 3339 X-Expires-After
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   "header 'X-Expires-After'=\"Mon Nov 30 15:58:19 GMT 2026\" is not an RFC 3339 date-time",
+ ]
```

# Test source

```ts
  146 |   {
  147 |     caseId: 'createUsersWithListInput:json',
  148 |     method: 'post',
  149 |     path: '/user/createWithList',
  150 |     defect: 'DEF-029',
  151 |     request: (c) => c.api.createUsersWithList([makeUser(c.ids.username())]),
  152 |   },
  153 |   {
  154 |     caseId: 'createUsersWithListInput:xml',
  155 |     method: 'post',
  156 |     path: '/user/createWithList',
  157 |     defect: 'DEF-029',
  158 |     request: (c) => c.api.createUsersWithList([makeUser(c.ids.username())], { accept: XML_TYPE }),
  159 |   },
  160 |   {
  161 |     caseId: 'loginUser:json',
  162 |     method: 'get',
  163 |     path: '/user/login',
  164 |     defect: 'DEF-016',
  165 |     request: (c) => c.api.login(c.user.username, c.user.password),
  166 |   },
  167 |   {
  168 |     caseId: 'loginUser:xml',
  169 |     method: 'get',
  170 |     path: '/user/login',
  171 |     defect: 'DEF-018',
  172 |     request: (c) => c.api.login(c.user.username, c.user.password, { accept: XML_TYPE }),
  173 |   },
  174 |   { caseId: 'logoutUser:json', method: 'get', path: '/user/logout', request: (c) => c.api.logout() },
  175 |   {
  176 |     caseId: 'logoutUser:xml',
  177 |     method: 'get',
  178 |     path: '/user/logout',
  179 |     request: (c) => c.api.logout({ accept: XML_TYPE }),
  180 |   },
  181 |   {
  182 |     caseId: 'getUserByName:json',
  183 |     method: 'get',
  184 |     path: '/user/{username}',
  185 |     request: (c) => c.api.getUser(c.user.username),
  186 |   },
  187 |   {
  188 |     caseId: 'getUserByName:xml',
  189 |     method: 'get',
  190 |     path: '/user/{username}',
  191 |     request: (c) => c.api.getUser(c.user.username, { accept: XML_TYPE }),
  192 |   },
  193 |   {
  194 |     caseId: 'updateUser:json',
  195 |     method: 'put',
  196 |     path: '/user/{username}',
  197 |     request: (c) => c.api.updateUser(c.user.username, { ...c.user, firstName: 'Updated' }),
  198 |   },
  199 |   {
  200 |     caseId: 'updateUser:xml',
  201 |     method: 'put',
  202 |     path: '/user/{username}',
  203 |     request: (c) =>
  204 |       c.api.updateUser(c.user.username, { ...c.user, firstName: 'Updated' }, { accept: XML_TYPE }),
  205 |   },
  206 |   {
  207 |     caseId: 'deleteUser',
  208 |     method: 'delete',
  209 |     path: '/user/{username}',
  210 |     defect: 'DEF-032',
  211 |     request: (c) => c.api.deleteUser(c.user.username),
  212 |   },
  213 | ];
  214 | 
  215 | const t = cases({
  216 |   level: 'L1',
  217 |   requirement: 'RQ-SPEC-VALID',
  218 |   risks: ['R-06', 'R-11', 'R-16', 'R-21', 'R-22'],
  219 | });
  220 | 
  221 | for (const r of RECIPES) {
  222 |   // Playwright resolves fixtures from the callback's destructuring pattern — destructure, then assemble
  223 |   t.testWith(
  224 |     'TC-CON-010',
  225 |     'Happy-path response conforms for every operation × media type',
  226 |     'P0',
  227 |     { param: r.caseId, known: r.defect ? [r.defect] : [] },
  228 |     async ({ api, ids, pet, order, user }) => {
  229 |       const response = await r.request({ api, ids, pet, order, user } as Ctx);
  230 |       expect(response.status).toBeGreaterThanOrEqual(200);
  231 |       expect(response.status).toBeLessThan(300);
  232 |       assertConforms(response, r.method, r.path);
  233 |     },
  234 |   );
  235 | }
  236 | 
  237 | t.testWith(
  238 |   'TC-CON-011',
  239 |   'login 200 carries X-Rate-Limit and RFC 3339 X-Expires-After',
  240 |   'P2',
  241 |   { requirement: 'RQ-USR-LOG', risks: ['R-21'], known: ['DEF-025'] },
  242 |   async ({ api, user }) => {
  243 |     const r = await api.login(user.username, user.password);
  244 |     expect(r.status).toBe(200);
  245 |     expect(r.headers.get('X-Rate-Limit') ?? '').toMatch(/^\d+$/);
> 246 |     expect(headerViolations(r.headers, operation('get', '/user/login').responseHeaders(200))).toEqual([]);
      |                                                                                               ^ Error: expect(received).toEqual(expected) // deep equality
  247 |   },
  248 | );
  249 | 
```