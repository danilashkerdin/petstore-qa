import { JSON_TYPE, errorSchemaErrors } from '../../src/qa/contract/index.js';
import { cases, expect } from '../../src/qa/test.js';
import type { ApiResponse, PetstoreClient } from '../../src/qa/client.js';

const WRITERS: Record<string, string | undefined> = {
  addPet: undefined,
  updatePet: undefined,
  placeOrder: undefined,
  createUser: undefined,
  updateUser: undefined,
  createWithList: undefined,
};
const send = (label: string, api: PetstoreClient, body: unknown) =>
  (
    ({
      addPet: (b: unknown) => api.addPet(b as never),
      updatePet: (b: unknown) => api.updatePet(b as never),
      placeOrder: (b: unknown) => api.placeOrder(b as never),
      createUser: (b: unknown) => api.createUser(b as never),
      updateUser: (b: unknown) => api.updateUser('qa_robustness_user', b as never),
      createWithList: (b: unknown) => api.createUsersWithList(b as never),
    }) as Record<string, (b: unknown) => Promise<ApiResponse>>
  )[label]!(body);

const t = cases({ level: 'L2', requirement: 'RQ-ROB-5XX', risks: ['R-07'], security: true });
const labels = Object.keys(WRITERS);

for (const label of labels) {
  t.testWith(
    'TC-SEC-ROB-001',
    'Malformed JSON on every writer → 4xx error envelope',
    'P1',
    { param: label, negative: true },
    async ({ api }) => {
      const r = await send(label, api, '{not json');
      expect(r.status).toBeGreaterThanOrEqual(400);
      expect(r.status).toBeLessThan(500);
      expect(errorSchemaErrors(r.body)).toEqual([]);
    },
  );
}

t.testWith(
  'TC-SEC-ROB-002',
  'JSON body declared with a wrong Content-Type → 400',
  'P2',
  { negative: true, risks: ['R-07', 'R-16'] },
  async ({ api }) => {
    expect((await api.addPet('<Pet><name>x</name></Pet>', { contentType: JSON_TYPE })).status).toBe(400);
  },
);

for (const [label, body] of [
  ['array', '[]'],
  ['string', '"str"'],
  ['number', '42'],
  ['bool', 'true'],
] as [string, string][]) {
  t.testWith(
    'TC-SEC-ROB-003',
    'Wrong JSON type (array/string/number/bool) → 400',
    'P2',
    { param: label, negative: true },
    async ({ api }) => {
      expect((await api.addPet(body)).status).toBe(400);
    },
  );
}

t.test('TC-SEC-ROB-004', 'Valid body with 1000 tags is accepted', 'P3', async ({ api, ids, cleanup }) => {
  const id = ids.next();
  cleanup(() => api.deletePet(id));
  const tags = Array.from({ length: 1000 }, (_, i) => ({ id: i, name: `tag-${i}` }));
  const r = await api.addPet({ id, name: 'x', photoUrls: [], tags });
  expect(r.status).toBe(200);
  expect((await api.getPet(id)).json().tags).toHaveLength(1000);
});

for (const [label, path] of [
  ['long-path', `/api/v3/pet/${'9'.repeat(5000)}`],
  ['long-query', `/api/v3/pet/findByStatus?status=${'a'.repeat(9000)}`],
] as [string, string][]) {
  t.testWith(
    'TC-SEC-ROB-005',
    'Very long path/query → 4xx, never 5xx',
    'P3',
    { param: label, negative: true, risks: ['R-18'] },
    async ({ api }) => {
      const r = await api.request('GET', path);
      expect(r.status).toBeGreaterThanOrEqual(400);
      expect(r.status).toBeLessThan(500);
    },
  );
}
