import {
  JSON_TYPE,
  XML_TYPE,
  bodyViolations,
  errorSchemaErrors,
  methodViolations,
} from '../../src/qa/contract/index.js';
import type { ApiResponse, PetstoreClient } from '../../src/qa/client.js';
import { cases, expect } from '../../src/qa/test.js';

const t = cases({ level: 'L1', requirement: 'RQ-HTTP-SEM', risks: ['R-17'] });

// (method, path template, needs the owned record id?)
const UNSUPPORTED: [string, string, boolean][] = [
  ['PATCH', '/pet/{}', true],
  ['PATCH', '/store/order/{}', true],
  ['PATCH', '/user/{}', true],
  ['PUT', '/pet/findByStatus', false],
  ['GET', '/pet', false],
  ['DELETE', '/store/inventory', false],
  ['POST', '/store/inventory', false],
  ['PUT', '/user/login', false],
  ['POST', '/user/logout', false],
  ['DELETE', '/user/login', false],
];

for (const [method, path, needsRecord] of UNSUPPORTED) {
  t.testWith(
    'TC-CON-016',
    'Unsupported method → 405 with Allow (RFC 9110 §15.4.6)',
    'P1',
    { param: `${method}-${path}`, defects: ['DEF-033'], known: ['DEF-017'] },
    async ({ api, pet, order, user }) => {
      const id = needsRecord
        ? path.includes('/pet')
          ? pet.id
          : path.includes('/order')
            ? order.id
            : user.username
        : '';
      const r = await api.api(method, path.replace('{}', String(id)));
      expect(r.status).toBe(405);
      expect(r.headers.has('allow'), `${method} ${path}: 405 without Allow`).toBe(true);
    },
  );
}

for (const [label, path] of [
  ['pet', '/api/v3/pet/1'],
  ['login', '/api/v3/user/login'],
  ['root', '/'],
] as const) {
  t.testWith(
    'TC-CON-017',
    'TRACE is disabled (403)',
    'P1',
    { param: label, risks: ['R-19'] },
    async ({ api }) => {
      const r = await api.request('TRACE', path);
      expect(r.status).toBe(403);
      expect(methodViolations('TRACE', r)).toEqual([]);
    },
  );
}

for (const [label, path] of [
  ['pet', '/pet/1'],
  ['inventory', '/store/inventory'],
  ['spec', '/openapi.json'],
] as const) {
  t.testWith(
    'TC-CON-018',
    'HEAD: GET headers, no body (RFC 9110 §9.3.2)',
    'P2',
    { param: label, risks: ['R-16'] },
    async ({ api }) => {
      const r = await api.api('HEAD', path);
      expect(r.status).toBe(200);
      expect(r.body).toBe('');
      expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
      expect(methodViolations('HEAD', r)).toEqual([]);
    },
  );
}

for (const [label, path, expected] of [
  ['pet', '/pet/1', ['DELETE', 'GET', 'HEAD', 'OPTIONS', 'POST']],
  ['login', '/user/login', ['GET', 'HEAD', 'OPTIONS']],
] as const) {
  t.testWith(
    'TC-CON-019',
    'OPTIONS lists the supported methods in Allow',
    'P2',
    { param: label },
    async ({ api }) => {
      const r = await api.api('OPTIONS', path);
      expect(r.status).toBe(200);
      expect(
        r.headers
          .get('allow')!
          .split(',')
          .map((m) => m.trim())
          .sort(),
      ).toEqual([...expected].sort());
    },
  );
}

for (const [label, path] of [
  ['root', '/nope'],
  ['pet-sub', '/pet/1/nope'],
  ['store-sub', '/store/nope'],
] as const) {
  t.testWith(
    'TC-CON-020',
    'Unknown API routes answer 404 with a JSON error envelope',
    'P2',
    { param: label, risks: ['R-11'] },
    async ({ api }) => {
      const r = await api.api('GET', path);
      expect(r.status).toBe(404);
      expect(errorSchemaErrors(r.body)).toEqual([]);
    },
  );
}

t.test('TC-CON-021', 'Framework errors use the {code, message} JSON envelope', 'P2', async ({ api, pet }) => {
  const responses: [number, Promise<ApiResponse>][] = [
    [400, api.getPet('abc')],
    [404, api.api('GET', '/nope')],
    [405, api.api('PATCH', `/pet/${pet.id}`)],
    [415, api.addPet(Buffer.from('x'), { contentType: 'text/plain' })],
  ];
  for (const [status, promise] of responses) {
    const r = await promise;
    expect(r.status).toBe(status);
    expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
    expect(errorSchemaErrors(r.body)).toEqual([]);
    expect(r.json().code).toBe(status);
  }
});

interface Bodied {
  label: string;
  make: (ctx: { api: PetstoreClient; own: Record<string, number | bigint> }) => Promise<ApiResponse>;
  defect?: string;
}

const JSON_BODIED: Bodied[] = [
  { label: 'getPet200', make: (c) => c.api.getPet(c.own.pet!) },
  { label: '400-bad-id', make: (c) => c.api.getPet('abc') },
  { label: '405', make: (c) => c.api.api('PATCH', `/pet/${c.own.pet}`) },
  { label: '404-pet', make: (c) => c.api.getPet(0), defect: 'DEF-016' },
  { label: '404-order', make: (c) => c.api.getOrder(0), defect: 'DEF-016' },
  { label: '404-user', make: (c) => c.api.getUser('no_such_user_zzz'), defect: 'DEF-016' },
  { label: 'logout', make: (c) => c.api.logout(), defect: 'DEF-016' },
  { label: 'login', make: (c) => c.api.login('a', 'b'), defect: 'DEF-016' },
  { label: 'deletePet', make: (c) => c.api.deletePet(c.own.pet!), defect: 'DEF-016' },
];
const XML_BODIED: Bodied[] = [
  { label: 'pet200', make: (c) => c.api.getPet(c.own.pet!, { accept: XML_TYPE }) },
  { label: 'order200', make: (c) => c.api.getOrder(c.own.order!, { accept: XML_TYPE }) },
  { label: 'findByStatus200', make: (c) => c.api.findPetsByStatus('available', { accept: XML_TYPE }) },
  { label: '400-bad-id', make: (c) => c.api.getPet('abc', { accept: XML_TYPE }) },
  { label: '405', make: (c) => c.api.api('PATCH', `/pet/${c.own.pet}`, { accept: XML_TYPE }) },
  {
    label: '415',
    make: (c) => c.api.addPet(Buffer.from('x'), { contentType: 'text/plain', accept: XML_TYPE }),
  },
  { label: '404-pet', make: (c) => c.api.getPet(0, { accept: XML_TYPE }), defect: 'DEF-018' },
  { label: '404-order', make: (c) => c.api.getOrder(0, { accept: XML_TYPE }), defect: 'DEF-018' },
  {
    label: '404-user',
    make: (c) => c.api.getUser('no_such_user_zzz', { accept: XML_TYPE }),
    defect: 'DEF-018',
  },
  { label: 'logout', make: (c) => c.api.logout({ accept: XML_TYPE }), defect: 'DEF-018' },
  { label: 'login', make: (c) => c.api.login('a', 'b', { accept: XML_TYPE }), defect: 'DEF-018' },
  { label: 'deletePet', make: (c) => c.api.deletePet(c.own.pet!, { accept: XML_TYPE }), defect: 'DEF-018' },
];

for (const b of JSON_BODIED) {
  t.testWith(
    'TC-CON-022',
    'application/json body is valid JSON (RFC 9110 §8.3)',
    'P1',
    { param: b.label, risks: ['R-16'], known: b.defect ? [b.defect] : [] },
    async ({ api, pet, order }) => {
      const r = await b.make({ api, own: { pet: pet.id!, order: order.id! } });
      expect(r.headers.get('content-type')?.startsWith(JSON_TYPE)).toBe(true);
      expect(bodyViolations(r)).toEqual([]);
    },
  );
}
for (const b of XML_BODIED) {
  t.testWith(
    'TC-CON-023',
    'application/xml body is well-formed XML (RFC 9110 §8.3)',
    'P1',
    { param: b.label, risks: ['R-16'], known: b.defect ? [b.defect] : [] },
    async ({ api, pet, order }) => {
      const r = await b.make({ api, own: { pet: pet.id!, order: order.id! } });
      expect(r.headers.get('content-type')?.startsWith(XML_TYPE)).toBe(true);
      expect(bodyViolations(r)).toEqual([]);
    },
  );
}
