# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l1_contract/http-semantics.spec.ts >> TC-CON-016 [DELETE-/store/inventory] >> Unsupported method → 405 with Allow (RFC 9110 §15.4.6)
- Location: src/qa/test.ts:157:7

# Error details

```
Error: DELETE /store/inventory: 405 without Allow

expect(received).toBe(expected) // Object.is equality

Expected: true
Received: false
```

# Test source

```ts
  1   | import {
  2   |   JSON_TYPE,
  3   |   XML_TYPE,
  4   |   bodyViolations,
  5   |   errorSchemaErrors,
  6   |   methodViolations,
  7   | } from '../../src/qa/contract/index.js';
  8   | import type { ApiResponse, PetstoreClient } from '../../src/qa/client.js';
  9   | import { cases, expect } from '../../src/qa/test.js';
  10  | 
  11  | const t = cases({ level: 'L1', requirement: 'RQ-HTTP-SEM', risks: ['R-17'] });
  12  | 
  13  | // (method, path template, needs the owned record id?)
  14  | const UNSUPPORTED: [string, string, boolean][] = [
  15  |   ['PATCH', '/pet/{}', true],
  16  |   ['PATCH', '/store/order/{}', true],
  17  |   ['PATCH', '/user/{}', true],
  18  |   ['PUT', '/pet/findByStatus', false],
  19  |   ['GET', '/pet', false],
  20  |   ['DELETE', '/store/inventory', false],
  21  |   ['POST', '/store/inventory', false],
  22  |   ['PUT', '/user/login', false],
  23  |   ['POST', '/user/logout', false],
  24  |   ['DELETE', '/user/login', false],
  25  | ];
  26  | 
  27  | for (const [method, path, needsRecord] of UNSUPPORTED) {
  28  |   t.testWith(
  29  |     'TC-CON-016',
  30  |     'Unsupported method → 405 with Allow (RFC 9110 §15.4.6)',
  31  |     'P1',
  32  |     { param: `${method}-${path}`, defects: ['DEF-033'], known: ['DEF-017'] },
  33  |     async ({ api, pet, order, user }) => {
  34  |       const id = needsRecord
  35  |         ? path.includes('/pet')
  36  |           ? pet.id
  37  |           : path.includes('/order')
  38  |             ? order.id
  39  |             : user.username
  40  |         : '';
  41  |       const r = await api.api(method, path.replace('{}', String(id)));
  42  |       expect(r.status).toBe(405);
> 43  |       expect(r.headers.has('allow'), `${method} ${path}: 405 without Allow`).toBe(true);
      |                                                                              ^ Error: DELETE /store/inventory: 405 without Allow
  44  |     },
  45  |   );
  46  | }
  47  | 
  48  | for (const [label, path] of [
  49  |   ['pet', '/api/v3/pet/1'],
  50  |   ['login', '/api/v3/user/login'],
  51  |   ['root', '/'],
  52  | ] as const) {
  53  |   t.testWith(
  54  |     'TC-CON-017',
  55  |     'TRACE is disabled (403)',
  56  |     'P1',
  57  |     { param: label, risks: ['R-19'] },
  58  |     async ({ api }) => {
  59  |       const r = await api.request('TRACE', path);
  60  |       expect(r.status).toBe(403);
  61  |       expect(methodViolations('TRACE', r)).toEqual([]);
  62  |     },
  63  |   );
  64  | }
  65  | 
  66  | for (const [label, path] of [
  67  |   ['pet', '/pet/1'],
  68  |   ['inventory', '/store/inventory'],
  69  |   ['spec', '/openapi.json'],
  70  | ] as const) {
  71  |   t.testWith(
  72  |     'TC-CON-018',
  73  |     'HEAD: GET headers, no body (RFC 9110 §9.3.2)',
  74  |     'P2',
  75  |     { param: label, risks: ['R-16'] },
  76  |     async ({ api }) => {
  77  |       const r = await api.api('HEAD', path);
  78  |       expect(r.status).toBe(200);
  79  |       expect(r.body).toBe('');
  80  |       expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
  81  |       expect(methodViolations('HEAD', r)).toEqual([]);
  82  |     },
  83  |   );
  84  | }
  85  | 
  86  | for (const [label, path, expected] of [
  87  |   ['pet', '/pet/1', ['DELETE', 'GET', 'HEAD', 'OPTIONS', 'POST']],
  88  |   ['login', '/user/login', ['GET', 'HEAD', 'OPTIONS']],
  89  | ] as const) {
  90  |   t.testWith(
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
```