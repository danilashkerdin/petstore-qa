import { cases, expect } from '../../src/qa/test.js';

const EVIL = 'https://evil.example';
const t = cases({ level: 'L1', requirement: 'RQ-SEC-HDR', risks: ['R-13'], security: true });

t.testWith(
  'TC-SEC-HDR-001',
  'API responses carry X-Content-Type-Options: nosniff',
  'P2',
  { known: ['DEF-020'] },
  async ({ api }) => {
    expect(((await api.getPet(1)).headers.get('X-Content-Type-Options') ?? '').toLowerCase()).toBe('nosniff');
  },
);

t.testWith(
  'TC-SEC-HDR-002',
  'Swagger UI has anti-framing headers (XFO or CSP)',
  'P2',
  { known: ['DEF-020'] },
  async ({ api }) => {
    const r = await api.request('GET', '/');
    expect(r.status).toBe(200);
    expect(r.headers.has('X-Frame-Options') || r.headers.has('Content-Security-Policy')).toBe(true);
  },
);

for (const [label, origin] of [
  ['evil', EVIL],
  ['null', 'null'],
] as const) {
  t.testWith(
    'TC-SEC-HDR-003',
    'CORS: no wildcard origin with credential headers',
    'P2',
    { param: label, known: ['DEF-021'] },
    async ({ api }) => {
      const preflight = await api.api('OPTIONS', '/pet/1', {
        accept: null,
        headers: {
          Origin: origin,
          'Access-Control-Request-Method': 'DELETE',
          'Access-Control-Request-Headers': 'api_key',
        },
      });
      const allowed = preflight.headers.get('Access-Control-Allow-Origin') ?? '';
      expect(allowed).not.toBe('*');
      expect(allowed).not.toBe(origin);
    },
  );
}
