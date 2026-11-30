import { FORM_TYPE, JSON_TYPE, errorSchemaErrors, operation } from '../../src/qa/contract/index.js';
import type { ApiResponse, Body } from '../../src/qa/client.js';
import type { Fixtures } from '../../src/qa/fixtures.js';
import type { RunIds } from '../../src/qa/ids.js';
import { makeOrder, makePet, makeUser, xmlBody } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

const PNG = Buffer.from('\x89PNG\r\n\x1a\n fake-image-payload \x00');
type Ctx = Fixtures & { ids: RunIds; pet: ReturnType<typeof makePet>; user: ReturnType<typeof makeUser> };
interface RequestOp {
  operationId: string;
  method: string;
  path: string;
  send: (c: Ctx, body: Body, contentType: string | null | undefined) => Promise<ApiResponse>;
  validBody: (c: Ctx) => Body;
  /** flat body suitable for form encoding; undefined when the contract does not declare the media type */
  formBody?: (c: Ctx) => Record<string, unknown>;
  /** XML root (class name) when XML is a declared request media type */
  xmlRoot?: string;
}

const OPS_LIST: RequestOp[] = [
  {
    operationId: 'addPet',
    method: 'post',
    path: '/pet',
    send: (c, b, ct) => c.api.addPet(b, { contentType: ct }),
    validBody: (c) => makePet(c.ids.next(), { name: c.ids.name('pet') }),
    formBody: (c) => ({ id: c.ids.next(), name: c.ids.name('form'), status: 'available' }),
    xmlRoot: 'Pet',
  },
  {
    operationId: 'updatePet',
    method: 'put',
    path: '/pet',
    send: (c, b, ct) => c.api.updatePet(b, { contentType: ct }),
    validBody: (c) => ({ ...c.pet, name: c.ids.name('updated') }),
    formBody: (c) => ({ id: c.pet.id, name: c.ids.name('updated'), status: 'available' }),
    xmlRoot: 'Pet',
  },
  {
    operationId: 'placeOrder',
    method: 'post',
    path: '/store/order',
    send: (c, b, ct) => c.api.placeOrder(b, { contentType: ct }),
    validBody: (c) => makeOrder(c.ids.next(), c.pet.id!, { complete: true }),
    formBody: (c) => ({ id: c.ids.next(), petId: c.pet.id, quantity: 1, status: 'placed', complete: 'true' }),
    xmlRoot: 'Order',
  },
  {
    operationId: 'createUser',
    method: 'post',
    path: '/user',
    send: (c, b, ct) => c.api.createUser(b, { contentType: ct }),
    validBody: (c) => makeUser(c.ids.username()),
    formBody: (c) => ({ id: c.ids.next(), username: c.ids.username(), firstName: 'Form' }),
    xmlRoot: 'User',
  },
  {
    operationId: 'updateUser',
    method: 'put',
    path: '/user/{username}',
    send: (c, b, ct) => c.api.updateUser(c.user.username, b, { contentType: ct }),
    validBody: (c) => ({ ...c.user, firstName: 'Updated' }),
    formBody: (c) => ({ id: c.user.id, username: c.user.username, firstName: 'Form' }),
    xmlRoot: 'User',
  },
  {
    operationId: 'createUsersWithListInput',
    method: 'post',
    path: '/user/createWithList',
    send: (c, b, ct) => c.api.createUsersWithList(b, { contentType: ct }),
    validBody: () => [makeUser('qa_list')],
  },
  {
    operationId: 'uploadFile',
    method: 'post',
    path: '/pet/{petId}/uploadImage',
    send: (c, b, ct) => c.api.uploadImage(c.pet.id!, b as Buffer | null, { contentType: ct ?? undefined }),
    validBody: () => PNG,
  },
];
const OPS: Record<string, RequestOp> = Object.fromEntries(OPS_LIST.map((o) => [o.operationId, o]));

const FORM_DEFECT: Record<string, string> = { createUser: 'DEF-012', updateUser: 'DEF-012' };

const t = cases({ level: 'L1', requirement: 'RQ-SPEC-VALID', risks: ['R-16'] });

for (const [opId, op] of Object.entries(OPS)) {
  for (const media of operation(op.method, op.path).requestMediaTypes) {
    const defect = media === FORM_TYPE ? FORM_DEFECT[opId] : undefined;
    t.testWith(
      'TC-CON-014',
      'Every declared request media type is accepted with 2xx',
      'P0',
      { param: `${opId}:${media.split('/').pop()}`, known: defect ? [defect] : [] },
      async ({ api, ids, pet, user, cleanup }) => {
        const c: Ctx = { api, ids, pet, user } as Ctx;
        let body: Body;
        const ct: string | null | undefined = media;
        if (media === FORM_TYPE) body = op.formBody!(c);
        else if (media === 'application/xml')
          body = xmlBody(op.xmlRoot!, op.validBody(c) as Record<string, unknown>);
        else {
          body = op.validBody(c);
          if (op.operationId === 'createUsersWithListInput') cleanup(() => api.deleteUser('qa_list'));
        }
        const r = await op.send(c, body, ct);
        try {
          expect(r.status, `${opId} with ${media}: ${r.body}`).toBeGreaterThanOrEqual(200);
          expect(r.status).toBeLessThan(300);
        } finally {
          // delete what a 2xx may have created (only records this test owns)
          const id =
            r.jsonSafe && typeof r.jsonSafe === 'object' ? (r.jsonSafe as { id?: number }).id : undefined;
          if (op.operationId === 'addPet' && typeof id === 'number') await api.deletePet(id);
          if (op.operationId === 'placeOrder' && typeof id === 'number') await api.deleteOrder(id);
          if (op.operationId === 'createUser') await api.deleteUser((body as { username: string }).username);
        }
      },
    );
  }
  t.testWith(
    'TC-CON-015',
    'Undeclared request media type → 415 (RFC 9110 §15.5.16)',
    'P1',
    { param: opId, requirement: 'RQ-HTTP-SEM', risks: ['R-11', 'R-16'], defects: ['DEF-033'] },
    async ({ api, ids, pet, user }) => {
      const r = await op.send(
        { api, ids, pet, user } as Ctx,
        Buffer.from('not-a-known-format'),
        'text/plain',
      );
      expect(r.status).toBe(415);
      expect(errorSchemaErrors(r.body)).toEqual([]);
    },
  );
  const bodyRequired = operation(op.method, op.path).bodyRequired;
  t.testWith(
    'TC-CON-013',
    'Missing body: declared error for required bodies, never 5xx for optional ones',
    'P0',
    { param: opId, requirement: 'RQ-ROB-5XX', risks: ['R-07'], known: bodyRequired ? [] : ['DEF-012'] },
    async ({ api, ids, pet, user }) => {
      const r = await op.send({ api, ids, pet, user } as Ctx, null, null);
      expect(r.status, `${opId} without body`).toBeLessThan(500);
      if (bodyRequired) expect(r.status).toBeGreaterThanOrEqual(400);
    },
  );
}

for (const [opId, defect] of [
  ['addPet', undefined],
  ['updatePet', undefined],
  ['placeOrder', 'DEF-012'],
  ['createUser', 'DEF-012'],
  ['updateUser', 'DEF-012'],
  ['createUsersWithListInput', 'DEF-012'],
] as const) {
  t.testWith(
    'TC-CON-012',
    'JSON null body is rejected with 4xx, never 5xx',
    'P1',
    { param: opId, requirement: 'RQ-ROB-5XX', risks: ['R-07'], known: defect ? [defect] : [] },
    async ({ api, ids, pet, user }) => {
      const r = await OPS[opId]!.send({ api, ids, pet, user } as Ctx, 'null', JSON_TYPE);
      expect(r.status).toBeGreaterThanOrEqual(400);
      expect(r.status).toBeLessThan(500);
    },
  );
}
