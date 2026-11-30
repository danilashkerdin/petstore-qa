import { XML_TYPE, assertConforms, headerViolations, operation } from '../../src/qa/contract/index.js';
import type { ApiResponse } from '../../src/qa/client.js';
import type { Fixtures } from '../../src/qa/fixtures.js';
import type { RunIds } from '../../src/qa/ids.js';
import { makeOrder, makePet, makeUser } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

type Ctx = Fixtures & {
  ids: RunIds;
  pet: ReturnType<typeof makePet>;
  order: ReturnType<typeof makeOrder>;
  user: ReturnType<typeof makeUser>;
};
interface Recipe {
  caseId: string;
  method: string;
  path: string;
  request: (c: Ctx) => Promise<ApiResponse>;
  defect?: string;
}

/** Happy path per operation × declared response media type — the single extension point of L1. */
const RECIPES: Recipe[] = [
  { caseId: 'getPetById:json', method: 'get', path: '/pet/{petId}', request: (c) => c.api.getPet(c.pet.id!) },
  {
    caseId: 'getPetById:xml',
    method: 'get',
    path: '/pet/{petId}',
    request: (c) => c.api.getPet(c.pet.id!, { accept: XML_TYPE }),
  },
  {
    caseId: 'addPet:json',
    method: 'post',
    path: '/pet',
    request: (c) => c.api.addPet(makePet(c.ids.next(), { name: c.ids.name('pet') })),
  },
  {
    caseId: 'addPet:xml',
    method: 'post',
    path: '/pet',
    request: (c) => c.api.addPet(makePet(c.ids.next(), { name: c.ids.name('pet') }), { accept: XML_TYPE }),
  },
  {
    caseId: 'updatePet:json',
    method: 'put',
    path: '/pet',
    request: (c) => c.api.updatePet({ ...c.pet, name: c.ids.name('updated') }),
  },
  {
    caseId: 'updatePet:xml',
    method: 'put',
    path: '/pet',
    request: (c) => c.api.updatePet({ ...c.pet, name: c.ids.name('updated') }, { accept: XML_TYPE }),
  },
  {
    caseId: 'findPetsByStatus:json',
    method: 'get',
    path: '/pet/findByStatus',
    request: (c) => c.api.findPetsByStatus(['available', 'pending']),
  },
  {
    caseId: 'findPetsByStatus:xml',
    method: 'get',
    path: '/pet/findByStatus',
    request: (c) => c.api.findPetsByStatus('available', { accept: XML_TYPE }),
  },
  {
    caseId: 'findPetsByTags:json',
    method: 'get',
    path: '/pet/findByTags',
    request: (c) => c.api.findPetsByTags('tag1'),
  },
  {
    caseId: 'findPetsByTags:xml',
    method: 'get',
    path: '/pet/findByTags',
    request: (c) => c.api.findPetsByTags('tag1', { accept: XML_TYPE }),
  },
  {
    caseId: 'updatePetWithForm:json',
    method: 'post',
    path: '/pet/{petId}',
    defect: 'DEF-023',
    request: (c) => c.api.updatePetWithForm(c.pet.id!, { name: c.ids.name('form'), status: 'sold' }),
  },
  {
    caseId: 'deletePet',
    method: 'delete',
    path: '/pet/{petId}',
    defect: 'DEF-032',
    request: (c) => c.api.deletePet(c.pet.id!),
  },
  // passes the (loose) ApiResponse schema; the real check is TC-PET-UPL-002
  {
    caseId: 'uploadFile:json',
    method: 'post',
    path: '/pet/{petId}/uploadImage',
    request: (c) => c.api.uploadImage(c.pet.id!),
  },
  {
    caseId: 'getInventory:json',
    method: 'get',
    path: '/store/inventory',
    request: (c) => c.api.getInventory(),
  },
  {
    caseId: 'placeOrder:json',
    method: 'post',
    path: '/store/order',
    request: (c) =>
      c.api.placeOrder(
        makeOrder(c.ids.next(), c.pet.id!, { quantity: 2, shipDate: '2026-05-05T10:00:00.000Z' }),
      ),
  },
  {
    caseId: 'getOrderById:json',
    method: 'get',
    path: '/store/order/{orderId}',
    request: (c) => c.api.getOrder(c.order.id!),
  },
  {
    caseId: 'getOrderById:xml',
    method: 'get',
    path: '/store/order/{orderId}',
    request: (c) => c.api.getOrder(c.order.id!, { accept: XML_TYPE }),
  },
  {
    caseId: 'deleteOrder',
    method: 'delete',
    path: '/store/order/{orderId}',
    defect: 'DEF-032',
    request: (c) => c.api.deleteOrder(c.order.id!),
  },
  {
    caseId: 'createUser:json',
    method: 'post',
    path: '/user',
    request: (c) => c.api.createUser(makeUser(c.ids.username())),
  },
  {
    caseId: 'createUser:xml',
    method: 'post',
    path: '/user',
    request: (c) => c.api.createUser(makeUser(c.ids.username()), { accept: XML_TYPE }),
  },
  {
    caseId: 'createUsersWithListInput:json',
    method: 'post',
    path: '/user/createWithList',
    defect: 'DEF-029',
    request: (c) => c.api.createUsersWithList([makeUser(c.ids.username())]),
  },
  {
    caseId: 'createUsersWithListInput:xml',
    method: 'post',
    path: '/user/createWithList',
    defect: 'DEF-029',
    request: (c) => c.api.createUsersWithList([makeUser(c.ids.username())], { accept: XML_TYPE }),
  },
  {
    caseId: 'loginUser:json',
    method: 'get',
    path: '/user/login',
    defect: 'DEF-016',
    request: (c) => c.api.login(c.user.username, c.user.password),
  },
  {
    caseId: 'loginUser:xml',
    method: 'get',
    path: '/user/login',
    defect: 'DEF-018',
    request: (c) => c.api.login(c.user.username, c.user.password, { accept: XML_TYPE }),
  },
  { caseId: 'logoutUser:json', method: 'get', path: '/user/logout', request: (c) => c.api.logout() },
  {
    caseId: 'logoutUser:xml',
    method: 'get',
    path: '/user/logout',
    request: (c) => c.api.logout({ accept: XML_TYPE }),
  },
  {
    caseId: 'getUserByName:json',
    method: 'get',
    path: '/user/{username}',
    request: (c) => c.api.getUser(c.user.username),
  },
  {
    caseId: 'getUserByName:xml',
    method: 'get',
    path: '/user/{username}',
    request: (c) => c.api.getUser(c.user.username, { accept: XML_TYPE }),
  },
  {
    caseId: 'updateUser:json',
    method: 'put',
    path: '/user/{username}',
    request: (c) => c.api.updateUser(c.user.username, { ...c.user, firstName: 'Updated' }),
  },
  {
    caseId: 'updateUser:xml',
    method: 'put',
    path: '/user/{username}',
    request: (c) =>
      c.api.updateUser(c.user.username, { ...c.user, firstName: 'Updated' }, { accept: XML_TYPE }),
  },
  {
    caseId: 'deleteUser',
    method: 'delete',
    path: '/user/{username}',
    defect: 'DEF-032',
    request: (c) => c.api.deleteUser(c.user.username),
  },
];

const t = cases({
  level: 'L1',
  requirement: 'RQ-SPEC-VALID',
  risks: ['R-06', 'R-11', 'R-16', 'R-21', 'R-22'],
});

for (const r of RECIPES) {
  // Playwright resolves fixtures from the callback's destructuring pattern — destructure, then assemble
  t.testWith(
    'TC-CON-010',
    'Happy-path response conforms for every operation × media type',
    'P0',
    { param: r.caseId, known: r.defect ? [r.defect] : [] },
    async ({ api, ids, pet, order, user }) => {
      const response = await r.request({ api, ids, pet, order, user } as Ctx);
      expect(response.status).toBeGreaterThanOrEqual(200);
      expect(response.status).toBeLessThan(300);
      assertConforms(response, r.method, r.path);
    },
  );
}

t.testWith(
  'TC-CON-011',
  'login 200 carries X-Rate-Limit and RFC 3339 X-Expires-After',
  'P2',
  { requirement: 'RQ-USR-LOG', risks: ['R-21'], known: ['DEF-025'] },
  async ({ api, user }) => {
    const r = await api.login(user.username, user.password);
    expect(r.status).toBe(200);
    expect(r.headers.get('X-Rate-Limit') ?? '').toMatch(/^\d+$/);
    expect(headerViolations(r.headers, operation('get', '/user/login').responseHeaders(200))).toEqual([]);
  },
);
