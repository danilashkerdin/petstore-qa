import { cases, expect } from '../../src/qa/test.js';

const t = cases({
  level: 'L1',
  requirement: 'RQ-SEC-DATA',
  risks: ['R-12'],
  security: true,
  known: ['DEF-019'],
});
const JAVA_CLASS = /(class |io\.swagger\.|java\.lang\.)/;

t.test('TC-SEC-DISC-001', 'Server header does not disclose the server version', 'P2', async ({ api }) => {
  const server = (await api.getPet(1)).headers.get('Server') ?? '';
  expect(server).not.toMatch(/\d+\.\d+/);
});

t.test('TC-SEC-DISC-002', 'OPTIONS does not publish a generated WADL', 'P2', async ({ api }) => {
  const r = await api.api('OPTIONS', '/pet/1', { accept: null });
  expect(r.headers.get('content-type')?.toLowerCase() ?? '').not.toContain('wadl');
  expect(r.body).not.toContain('generatedBy');
});

t.test(
  'TC-SEC-DISC-003',
  'Error messages leak no Java classes or object dumps',
  'P2',
  async ({ api, ids }) => {
    const responses = [
      await api.getPet('abc'),
      await api.addPet(makePetBody(ids.next()), { contentType: null }),
    ];
    for (const r of responses) {
      expect(r.status).toBeGreaterThanOrEqual(400);
      expect(r.body).not.toMatch(JAVA_CLASS);
    }
  },
);

const makePetBody = (id: number) =>
  JSON.stringify({ id, name: 'x', photoUrls: ['https://example.com/d.jpg'], status: 'available' });
