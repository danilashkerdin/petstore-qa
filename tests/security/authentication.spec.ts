import { cases, expect } from '../../src/qa/test.js';

/** Authentication edge cases beyond the L2 decision table (TC-USR-LOG-002…004). */
const t = cases({
  level: 'L2',
  requirement: 'RQ-SEC-INJ',
  risks: ['R-03', 'R-19'],
  security: true,
  known: ['DEF-002'],
});

const SQLI = "' OR '1'='1";
for (const [label, [username, password]] of [
  ['or-1-equals-1', [SQLI, SQLI]],
  ['comment', ["admin' --", 'x']],
  ['numeric-or', ["1' OR 1=1--", 'x']],
] as [string, [string, string]][]) {
  t.testWith(
    'TC-SEC-AUTHN-001',
    'login with SQL-injection payloads → 400, no session',
    'P0',
    { param: label },
    async ({ api }) => {
      const r = await api.login(username, password);
      expect(r.status).toBe(400);
      expect(r.headers.has('X-Expires-After')).toBe(false);
    },
  );
}

t.testWith(
  'TC-SEC-AUTHN-002',
  'login for a deleted user → 400',
  'P1',
  { requirement: 'RQ-SEC-AUTHN', risks: ['R-03'] },
  async ({ api, user }) => {
    expect((await api.deleteUser(user.username)).status).toBe(200);
    expect((await api.login(user.username, user.password)).status).toBe(400);
  },
);
