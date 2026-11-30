# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: security/headers-cors.spec.ts >> TC-SEC-HDR-001 >> API responses carry X-Content-Type-Options: nosniff
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: "nosniff"
Received: ""
```

# Test source

```ts
  1  | import { cases, expect } from '../../src/qa/test.js';
  2  | 
  3  | const EVIL = 'https://evil.example';
  4  | const t = cases({ level: 'L1', requirement: 'RQ-SEC-HDR', risks: ['R-13'], security: true });
  5  | 
  6  | t.testWith(
  7  |   'TC-SEC-HDR-001',
  8  |   'API responses carry X-Content-Type-Options: nosniff',
  9  |   'P2',
  10 |   { known: ['DEF-020'] },
  11 |   async ({ api }) => {
> 12 |     expect(((await api.getPet(1)).headers.get('X-Content-Type-Options') ?? '').toLowerCase()).toBe('nosniff');
     |                                                                                               ^ Error: expect(received).toBe(expected) // Object.is equality
  13 |   },
  14 | );
  15 | 
  16 | t.testWith(
  17 |   'TC-SEC-HDR-002',
  18 |   'Swagger UI has anti-framing headers (XFO or CSP)',
  19 |   'P2',
  20 |   { known: ['DEF-020'] },
  21 |   async ({ api }) => {
  22 |     const r = await api.request('GET', '/');
  23 |     expect(r.status).toBe(200);
  24 |     expect(r.headers.has('X-Frame-Options') || r.headers.has('Content-Security-Policy')).toBe(true);
  25 |   },
  26 | );
  27 | 
  28 | for (const [label, origin] of [
  29 |   ['evil', EVIL],
  30 |   ['null', 'null'],
  31 | ] as const) {
  32 |   t.testWith(
  33 |     'TC-SEC-HDR-003',
  34 |     'CORS: no wildcard origin with credential headers',
  35 |     'P2',
  36 |     { param: label, known: ['DEF-021'] },
  37 |     async ({ api }) => {
  38 |       const preflight = await api.api('OPTIONS', '/pet/1', {
  39 |         accept: null,
  40 |         headers: {
  41 |           Origin: origin,
  42 |           'Access-Control-Request-Method': 'DELETE',
  43 |           'Access-Control-Request-Headers': 'api_key',
  44 |         },
  45 |       });
  46 |       const allowed = preflight.headers.get('Access-Control-Allow-Origin') ?? '';
  47 |       expect(allowed).not.toBe('*');
  48 |       expect(allowed).not.toBe(origin);
  49 |     },
  50 |   );
  51 | }
  52 | 
```