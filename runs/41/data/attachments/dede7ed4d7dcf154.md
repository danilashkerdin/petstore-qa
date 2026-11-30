# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l1_contract/http-semantics.spec.ts >> TC-CON-022 [login] >> application/json body is valid JSON (RFC 9110 §8.3)
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   "200: Content-Type is application/json but the body is not JSON_TYPE: \"Logged in user session: 4561218418386200576\"",
+ ]
```

# Test source

```ts
  91  |     'TC-CON-019',
  92  |     'OPTIONS lists the supported methods in Allow',
  93  |     'P2',
  94  |     { param: label },
  95  |     async ({ api }) => {
  96  |       const r = await api.api('OPTIONS', path);
  97  |       expect(r.status).toBe(200);
  98  |       expect(
  99  |         r.headers
  100 |           .get('allow')!
  101 |           .split(',')
  102 |           .map((m) => m.trim())
  103 |           .sort(),
  104 |       ).toEqual([...expected].sort());
  105 |     },
  106 |   );
  107 | }
  108 | 
  109 | for (const [label, path] of [
  110 |   ['root', '/nope'],
  111 |   ['pet-sub', '/pet/1/nope'],
  112 |   ['store-sub', '/store/nope'],
  113 | ] as const) {
  114 |   t.testWith(
  115 |     'TC-CON-020',
  116 |     'Unknown API routes answer 404 with a JSON error envelope',
  117 |     'P2',
  118 |     { param: label, risks: ['R-11'] },
  119 |     async ({ api }) => {
  120 |       const r = await api.api('GET', path);
  121 |       expect(r.status).toBe(404);
  122 |       expect(errorSchemaErrors(r.body)).toEqual([]);
  123 |     },
  124 |   );
  125 | }
  126 | 
  127 | t.test('TC-CON-021', 'Framework errors use the {code, message} JSON envelope', 'P2', async ({ api, pet }) => {
  128 |   const responses: [number, Promise<ApiResponse>][] = [
  129 |     [400, api.getPet('abc')],
  130 |     [404, api.api('GET', '/nope')],
  131 |     [405, api.api('PATCH', `/pet/${pet.id}`)],
  132 |     [415, api.addPet(Buffer.from('x'), { contentType: 'text/plain' })],
  133 |   ];
  134 |   for (const [status, promise] of responses) {
  135 |     const r = await promise;
  136 |     expect(r.status).toBe(status);
  137 |     expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
  138 |     expect(errorSchemaErrors(r.body)).toEqual([]);
  139 |     expect(r.json().code).toBe(status);
  140 |   }
  141 | });
  142 | 
  143 | interface Bodied {
  144 |   label: string;
  145 |   make: (ctx: { api: PetstoreClient; own: Record<string, number | bigint> }) => Promise<ApiResponse>;
  146 |   defect?: string;
  147 | }
  148 | 
  149 | const JSON_BODIED: Bodied[] = [
  150 |   { label: 'getPet200', make: (c) => c.api.getPet(c.own.pet!) },
  151 |   { label: '400-bad-id', make: (c) => c.api.getPet('abc') },
  152 |   { label: '405', make: (c) => c.api.api('PATCH', `/pet/${c.own.pet}`) },
  153 |   { label: '404-pet', make: (c) => c.api.getPet(0), defect: 'DEF-016' },
  154 |   { label: '404-order', make: (c) => c.api.getOrder(0), defect: 'DEF-016' },
  155 |   { label: '404-user', make: (c) => c.api.getUser('no_such_user_zzz'), defect: 'DEF-016' },
  156 |   { label: 'logout', make: (c) => c.api.logout(), defect: 'DEF-016' },
  157 |   { label: 'login', make: (c) => c.api.login('a', 'b'), defect: 'DEF-016' },
  158 |   { label: 'deletePet', make: (c) => c.api.deletePet(c.own.pet!), defect: 'DEF-016' },
  159 | ];
  160 | const XML_BODIED: Bodied[] = [
  161 |   { label: 'pet200', make: (c) => c.api.getPet(c.own.pet!, { accept: XML_TYPE }) },
  162 |   { label: 'order200', make: (c) => c.api.getOrder(c.own.order!, { accept: XML_TYPE }) },
  163 |   { label: 'findByStatus200', make: (c) => c.api.findPetsByStatus('available', { accept: XML_TYPE }) },
  164 |   { label: '400-bad-id', make: (c) => c.api.getPet('abc', { accept: XML_TYPE }) },
  165 |   { label: '405', make: (c) => c.api.api('PATCH', `/pet/${c.own.pet}`, { accept: XML_TYPE }) },
  166 |   {
  167 |     label: '415',
  168 |     make: (c) => c.api.addPet(Buffer.from('x'), { contentType: 'text/plain', accept: XML_TYPE }),
  169 |   },
  170 |   { label: '404-pet', make: (c) => c.api.getPet(0, { accept: XML_TYPE }), defect: 'DEF-018' },
  171 |   { label: '404-order', make: (c) => c.api.getOrder(0, { accept: XML_TYPE }), defect: 'DEF-018' },
  172 |   {
  173 |     label: '404-user',
  174 |     make: (c) => c.api.getUser('no_such_user_zzz', { accept: XML_TYPE }),
  175 |     defect: 'DEF-018',
  176 |   },
  177 |   { label: 'logout', make: (c) => c.api.logout({ accept: XML_TYPE }), defect: 'DEF-018' },
  178 |   { label: 'login', make: (c) => c.api.login('a', 'b', { accept: XML_TYPE }), defect: 'DEF-018' },
  179 |   { label: 'deletePet', make: (c) => c.api.deletePet(c.own.pet!, { accept: XML_TYPE }), defect: 'DEF-018' },
  180 | ];
  181 | 
  182 | for (const b of JSON_BODIED) {
  183 |   t.testWith(
  184 |     'TC-CON-022',
  185 |     'application/json body is valid JSON (RFC 9110 §8.3)',
  186 |     'P1',
  187 |     { param: b.label, risks: ['R-16'], known: b.defect ? [b.defect] : [] },
  188 |     async ({ api, pet, order }) => {
  189 |       const r = await b.make({ api, own: { pet: pet.id!, order: order.id! } });
  190 |       expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
> 191 |       expect(bodyViolations(r)).toEqual([]);
      |                                 ^ Error: expect(received).toEqual(expected) // deep equality
  192 |     },
  193 |   );
  194 | }
  195 | for (const b of XML_BODIED) {
  196 |   t.testWith(
  197 |     'TC-CON-023',
  198 |     'application/xml body is well-formed XML (RFC 9110 §8.3)',
  199 |     'P1',
  200 |     { param: b.label, risks: ['R-16'], known: b.defect ? [b.defect] : [] },
  201 |     async ({ api, pet, order }) => {
  202 |       const r = await b.make({ api, own: { pet: pet.id!, order: order.id! } });
  203 |       expect(r.headers.get('content-type')?.startsWith(XML_TYPE)).toBe(true);
  204 |       expect(bodyViolations(r)).toEqual([]);
  205 |     },
  206 |   );
  207 | }
  208 | 
```