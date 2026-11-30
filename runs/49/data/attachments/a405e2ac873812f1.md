# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: security/authentication.spec.ts >> TC-SEC-AUTHN-002 >> login for a deleted user → 400
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 400
Received: 200
```

# Test source

```ts
  1  | import { cases, expect } from '../../src/qa/test.js';
  2  | 
  3  | /** Authentication edge cases beyond the L2 decision table (TC-USR-LOG-002…004). */
  4  | const t = cases({
  5  |   level: 'L2',
  6  |   requirement: 'RQ-SEC-INJ',
  7  |   risks: ['R-03', 'R-19'],
  8  |   security: true,
  9  |   known: ['DEF-002'],
  10 | });
  11 | 
  12 | const SQLI = "' OR '1'='1";
  13 | for (const [label, [username, password]] of [
  14 |   ['or-1-equals-1', [SQLI, SQLI]],
  15 |   ['comment', ["admin' --", 'x']],
  16 |   ['numeric-or', ["1' OR 1=1--", 'x']],
  17 | ] as [string, [string, string]][]) {
  18 |   t.testWith(
  19 |     'TC-SEC-AUTHN-001',
  20 |     'login with SQL-injection payloads → 400, no session',
  21 |     'P0',
  22 |     { param: label },
  23 |     async ({ api }) => {
  24 |       const r = await api.login(username, password);
  25 |       expect(r.status).toBe(400);
  26 |       expect(r.headers.has('X-Expires-After')).toBe(false);
  27 |     },
  28 |   );
  29 | }
  30 | 
  31 | t.testWith(
  32 |   'TC-SEC-AUTHN-002',
  33 |   'login for a deleted user → 400',
  34 |   'P1',
  35 |   { requirement: 'RQ-SEC-AUTHN', risks: ['R-03'] },
  36 |   async ({ api, user }) => {
  37 |     expect((await api.deleteUser(user.username)).status).toBe(200);
> 38 |     expect((await api.login(user.username, user.password)).status).toBe(400);
     |                                                                    ^ Error: expect(received).toBe(expected) // Object.is equality
  39 |   },
  40 | );
  41 | 
```