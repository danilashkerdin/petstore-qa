import {
  mediaType,
  operation,
  operations,
  validateSpec,
  spec,
  specBytes,
  sha256Hex,
  EXPECTED_SHA256,
} from '../../src/qa/contract/index.js';
import { cases, expect } from '../../src/qa/test.js';

const t = cases({ level: 'L1', requirement: 'RQ-SPEC-VALID', risks: ['R-10'] });

t.test('TC-CON-001', 'Frozen contract is a valid OpenAPI 3.0 document', 'P0', async () => {
  expect(validateSpec(spec())).toEqual([]);
});

t.test('TC-CON-002', 'Frozen contract sha256 matches the pin', 'P0', async () => {
  expect(sha256Hex(specBytes())).toBe(EXPECTED_SHA256);
});

t.testWith(
  'TC-CON-003',
  'Deployed contract is byte-identical to the frozen snapshot',
  'P0',
  { requirement: 'RQ-SPEC-DRIFT' },
  async ({ api }) => {
    const r = await api.api('GET', '/openapi.json');
    expect(r.status).toBe(200);
    expect(sha256Hex(r.body)).toBe(sha256Hex(specBytes()));
  },
);

t.testWith(
  'TC-CON-004',
  'Deployed contract is served as application/json',
  'P2',
  { requirement: 'RQ-SPEC-DRIFT', risks: ['R-16'] },
  async ({ api }) => {
    const r = await api.api('GET', '/openapi.json');
    expect(mediaType(r.headers.get('content-type'))).toBe('application/json');
    expect(r.json().openapi).toBe('3.0.2');
  },
);

t.test('TC-CON-005', 'Contract shape: 19 operations, 8 schemas, 2 security schemes', 'P1', async () => {
  expect(operations()).toHaveLength(19);
  expect(Object.keys(spec().components.schemas)).toHaveLength(8);
  expect(Object.keys(spec().components.securitySchemes).sort()).toEqual(['api_key', 'petstore_auth']);
  const protectedOps = operations()
    .filter((o) => o.requiredSchemes.length > 0)
    .map((o) => o.key)
    .sort();
  expect(protectedOps).toEqual(
    [
      'PUT /pet',
      'POST /pet',
      'GET /pet/findByStatus',
      'GET /pet/findByTags',
      'GET /pet/{petId}',
      'POST /pet/{petId}',
      'DELETE /pet/{petId}',
      'POST /pet/{petId}/uploadImage',
      'GET /store/inventory',
    ].sort(),
  );
  expect(operation('get', '/pet/{petId}').operationId).toBe('getPetById');
});

t.testWith(
  'TC-CON-024',
  'HEAD /openapi.json answers 200 without a body',
  'P3',
  { requirement: 'RQ-SPEC-DRIFT', risks: ['R-16'] },
  async ({ api }) => {
    const r = await api.api('HEAD', '/openapi.json');
    expect(r.status).toBe(200);
    expect(r.body).toBe('');
  },
);
