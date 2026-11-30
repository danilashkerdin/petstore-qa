import { JSON_TYPE } from '../../src/qa/contract/index.js';
import { cases, expect } from '../../src/qa/test.js';

/** Payloads must be treated as data: rejected with 4xx or stored verbatim, never interpreted. */
const t = cases({ level: 'L2', requirement: 'RQ-SEC-INJ', risks: ['R-19'], security: true });

const XXE = `<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>
<Pet><id>{id}</id><name>&xxe;</name><photoUrls><photoUrl>x</photoUrl></photoUrls></Pet>`;
const XSS = '<script>alert(document.domain)</script>';

t.testWith(
  'TC-SEC-INJ-001',
  'XXE entity in XML body is not expanded (4xx)',
  'P0',
  { negative: true },
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deletePet(id));
    const r = await api.addPet(XXE.replace('{id}', String(id)), { contentType: 'application/xml' });
    expect(r.status).toBe(400);
    expect(r.body).not.toContain('root:');
  },
);

for (const [label, payload] of [
  ['quote', "1' OR '1'='1"],
  ['numeric', '1 OR 1=1'],
  ['stacked', '1;DROP TABLE PET'],
  ['union', '1 UNION SELECT NULL--'],
] as [string, string][]) {
  t.testWith(
    'TC-SEC-INJ-002',
    'SQL injection in path parameter → 400',
    'P1',
    { param: label, negative: true },
    async ({ api }) => {
      const r = await api.getPet(payload);
      expect(r.status).toBe(400);
      expect(r.body).not.toContain('root:');
      expect(r.body).not.toContain('SQL');
    },
  );
}

t.test(
  'TC-SEC-INJ-003',
  'Stored XSS payload is returned as JSON data, never as HTML',
  'P1',
  async ({ api, petFactory }) => {
    const pet = await petFactory({ name: XSS });
    const r = await api.getPet(pet.id!);
    expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
    expect(r.json().name).toBe(XSS); // verbatim: output encoding is the consumer's job
  },
);

for (const [label, payload] of [
  ['traversal', '..%2F..%2Fetc%2Fpasswd'],
  ['double-encoded', '%2e%2e%2f%2e%2e%2fetc%2fpasswd'],
  ['dots', '....//....//etc/passwd'],
] as [string, string][]) {
  t.testWith(
    'TC-SEC-INJ-004',
    'Path traversal in username never reaches files (404)',
    'P1',
    { param: label, negative: true },
    async ({ api }) => {
      const r = await api.request('GET', `/api/v3/user/${payload}`);
      expect(r.status).toBe(404);
      expect(r.body).not.toContain('root:');
    },
  );
}

t.testWith(
  'TC-SEC-INJ-005',
  'NoSQL operator object as a field value is rejected (400)',
  'P2',
  { negative: true },
  async ({ api, ids }) => {
    expect((await api.addPet({ id: ids.next(), name: { $gt: '' }, photoUrls: [] })).status).toBe(400);
  },
);

for (const [label, payload] of [
  ['quote-dash', "available'--"],
  ['stacked', 'available; DROP TABLE PET;--'],
  ['or', "john@email.com' OR '1'='1"],
] as [string, string][]) {
  t.testWith(
    'TC-SEC-INJ-006',
    'Injection strings in query are validated, not run',
    'P2',
    { param: label, negative: true },
    async ({ api }) => {
      expect((await api.findPetsByStatus(payload)).status).toBe(400);
    },
  );
}
