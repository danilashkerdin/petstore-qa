# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: security/information-disclosure.spec.ts >> TC-SEC-DISC-003 >> Error messages leak no Java classes or object dumps
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).not.toMatch(expected)

Expected pattern: not /(class |io\.swagger\.|java\.lang\.)/
Received string:      "{\"code\":400,\"message\":\"Input error: couldn't convert `abc` to type `class java.lang.Long`\"}"
```

# Test source

```ts
  1  | import { cases, expect } from '../../src/qa/test.js';
  2  | 
  3  | const t = cases({
  4  |   level: 'L1',
  5  |   requirement: 'RQ-SEC-DATA',
  6  |   risks: ['R-12'],
  7  |   security: true,
  8  |   known: ['DEF-019'],
  9  | });
  10 | const JAVA_CLASS = /(class |io\.swagger\.|java\.lang\.)/;
  11 | 
  12 | t.test('TC-SEC-DISC-001', 'Server header does not disclose the server version', 'P2', async ({ api }) => {
  13 |   const server = (await api.getPet(1)).headers.get('Server') ?? '';
  14 |   expect(server).not.toMatch(/\d+\.\d+/);
  15 | });
  16 | 
  17 | t.test('TC-SEC-DISC-002', 'OPTIONS does not publish a generated WADL', 'P2', async ({ api }) => {
  18 |   const r = await api.api('OPTIONS', '/pet/1', { accept: null });
  19 |   expect(r.headers.get('content-type')?.toLowerCase() ?? '').not.toContain('wadl');
  20 |   expect(r.body).not.toContain('generatedBy');
  21 | });
  22 | 
  23 | t.test(
  24 |   'TC-SEC-DISC-003',
  25 |   'Error messages leak no Java classes or object dumps',
  26 |   'P2',
  27 |   async ({ api, ids }) => {
  28 |     const responses = [
  29 |       await api.getPet('abc'),
  30 |       await api.addPet(makePetBody(ids.next()), { contentType: null }),
  31 |     ];
  32 |     for (const r of responses) {
  33 |       expect(r.status).toBeGreaterThanOrEqual(400);
> 34 |       expect(r.body).not.toMatch(JAVA_CLASS);
     |                          ^ Error: expect(received).not.toMatch(expected)
  35 |     }
  36 |   },
  37 | );
  38 | 
  39 | const makePetBody = (id: number) =>
  40 |   JSON.stringify({ id, name: 'x', photoUrls: ['https://example.com/d.jpg'], status: 'available' });
  41 | 
```