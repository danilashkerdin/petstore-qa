import { XML_TYPE, assertConforms } from '../../../src/qa/contract/index.js';
import { INT32_MAX, INT64_MAX, MISSING_ID, OWN, own } from '../../../src/qa/fixtures.js';
import type { PetstoreClient, ApiResponse } from '../../../src/qa/client.js';
import { makeOrder, xmlBody } from '../../../src/qa/models.js';
import { cases, expect } from '../../../src/qa/test.js';

const SHIP_DATE = '2026-05-05T10:00:00.000Z';
const t = cases({ level: 'L2', requirement: 'RQ-ORD-PLC', risks: ['R-15'] });

interface OrderBody {
  id: number;
  petId: number | bigint;
  quantity: number;
  status: string;
  complete: boolean;
  shipDate?: string;
}
const place = async (
  api: PetstoreClient,
  petId: number | bigint,
  orderId: number,
  fields: Record<string, unknown> = {},
): Promise<{ r: ApiResponse; body: OrderBody }> => {
  const r = await api.placeOrder(makeOrder(orderId, petId, fields));
  expect(r.status).toBe(200);
  return { r, body: r.json<OrderBody>() };
};

t.test(
  'TC-ORD-PLC-001',
  'Place a valid order: 200, body conforms, retrievable',
  'P0',
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const { r, body } = await place(api, pet.id!, id, { quantity: 2, shipDate: SHIP_DATE });
    assertConforms(r, 'post', '/store/order');
    expect(body.id).toBe(id);
    expect((await api.getOrder(id)).json()).toEqual(body);
  },
);

t.testWith(
  'TC-ORD-PLC-002',
  'Place an order with an XML body',
  'P1',
  { risks: ['R-16'] },
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const r = await api.placeOrder(xmlBody('Order', makeOrder(id, pet.id!, { complete: true })), {
      contentType: XML_TYPE,
    });
    expect(r.status).toBe(200);
    expect((await api.getOrder(id)).json<OrderBody>().complete).toBe(true);
  },
);

t.testWith(
  'TC-ORD-PLC-003',
  'Place an order with a form body',
  'P1',
  { risks: ['R-16'] },
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const form = { id, petId: pet.id, quantity: 4, status: 'placed', complete: 'true' };
    expect((await api.placeOrder(form, { contentType: 'application/x-www-form-urlencoded' })).status).toBe(
      200,
    );
    expect((await api.getOrder(id)).json<OrderBody>().quantity).toBe(4);
  },
);

t.test(
  'TC-ORD-PLC-004',
  'shipDate round-trips (RFC 3339, normalised to UTC)',
  'P2',
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    expect(
      (await place(api, pet.id!, id, { shipDate: SHIP_DATE })).body.shipDate?.startsWith(
        '2026-05-05T10:00:00',
      ),
    ).toBe(true);
  },
);

t.testWith(
  'TC-ORD-PLC-005',
  'quantity int32 boundaries: max ok, max+1 → 400',
  'P2',
  { negative: true },
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    expect((await place(api, pet.id!, id, { quantity: INT32_MAX })).body.quantity).toBe(INT32_MAX);
    expect((await api.placeOrder(makeOrder(ids.next(), pet.id!, { quantity: INT32_MAX + 1 }))).status).toBe(
      400,
    );
  },
);

t.testWith(
  'TC-ORD-PLC-006',
  'petId int64 max is accepted (boundary)',
  'P3',
  {},
  async ({ api, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const r = await place(api, INT64_MAX, id);
    expect(r.r.body).toContain('"petId":9223372036854775807');
  },
);

t.testWith(
  'TC-ORD-PLC-007',
  'Negative quantity is rejected (domain rule: quantity ≥ 1)',
  'P2',
  { negative: true, known: ['DEF-014'] },
  async ({ api, pet, ids }) => {
    const r = await api.placeOrder(makeOrder(ids.next(), pet.id!, { quantity: -5 }));
    expect(r.status).toBeGreaterThanOrEqual(400);
    expect(r.status).toBeLessThan(500);
  },
);

t.test(
  'TC-ORD-PLC-008',
  'complete defaults to false when omitted',
  'P3',
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    expect(
      (await api.placeOrder({ id, petId: pet.id, quantity: 1, status: 'placed' })).json<OrderBody>().complete,
    ).toBe(false);
  },
);

t.testWith(
  'TC-ORD-PLC-009',
  'Order without id is retrievable by the returned id',
  'P3',
  { risks: ['R-20'] },
  async ({ api, pet, cleanup }) => {
    const r = await api.placeOrder({ petId: pet.id, quantity: 1, status: 'placed' });
    expect(r.status).toBe(200);
    const returned = r.json<OrderBody>().id;
    cleanup(() => api.deleteOrder(returned));
    expect((await api.getOrder(returned)).json<OrderBody>().petId).toBe(pet.id);
  },
);

t.testWith(
  'TC-ORD-PLC-010',
  'Form body without complete (optional field) never yields 5xx',
  'P1',
  { negative: true, risks: ['R-07', 'R-16'], known: ['DEF-012'] },
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const r = await api.placeOrder(
      { id, petId: pet.id, quantity: 1, status: 'placed' },
      { contentType: 'application/x-www-form-urlencoded' },
    );
    expect(r.status).toBeLessThan(500);
  },
);

t.testWith(
  'TC-ORD-PLC-011',
  'Form body honours the supplied shipDate',
  'P3',
  { risks: ['R-23'], known: ['DEF-028'] },
  async ({ api, pet, ids, cleanup }) => {
    const id = ids.next();
    cleanup(() => api.deleteOrder(id));
    const form = { id, petId: pet.id, quantity: 1, status: 'placed', complete: 'true', shipDate: SHIP_DATE };
    const r = await api.placeOrder(form, { contentType: 'application/x-www-form-urlencoded' });
    expect(r.status).toBe(200);
    expect(r.json<OrderBody>().shipDate?.startsWith('2026-05-05T10:00:00')).toBe(true);
  },
);

t.testWith(
  'TC-ORD-PLC-012',
  'Two orders without id get distinct ids',
  'P3',
  { risks: ['R-20'], known: ['DEF-027'] },
  async ({ api, pet, cleanup }) => {
    const first = await api.placeOrder({ petId: pet.id, quantity: 1, status: 'placed' });
    const second = await api.placeOrder({ petId: pet.id, quantity: 7, status: 'placed' });
    const [a, b] = [first.json<OrderBody>(), second.json<OrderBody>()];
    for (const body of [a, b]) cleanup(() => api.deleteOrder(body.id));
    expect(a.id).not.toBe(b.id);
    expect((await api.getOrder(a.id)).json<OrderBody>().quantity).toBe(1);
  },
);

// ----------------------------------------------------------------------------- GET / DELETE /store/order/{orderId}
const ORDER_ID_CLASSES: [number | bigint | string | typeof OWN, number, string][] = [
  [OWN, 200, 'valid'],
  [MISSING_ID, 404, 'missing'],
  ['abc', 400, 'non-integer'],
  ['9223372036854775808', 400, 'int64-overflow'],
  [INT64_MAX, 404, 'int64-max'],
  [-1, 404, 'negative'],
  [0, 404, 'zero'],
];
const g = cases({ level: 'L2', requirement: 'RQ-ORD-GET', risks: ['R-02'] });

g.test('TC-ORD-GET-001', 'Get an existing order: 200 with the stored body', 'P0', async ({ api, order }) => {
  const r = await api.getOrder(order.id!);
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/store/order/{orderId}');
  expect(r.json<OrderBody>().id).toBe(order.id);
});

for (const [value, expected, label] of ORDER_ID_CLASSES) {
  g.testWith(
    'TC-ORD-GET-002',
    'orderId equivalence classes and int64 boundaries',
    'P0',
    { param: label, negative: true, risks: ['R-15', 'R-11'], defects: ['DEF-034'] },
    async ({ api, order }) => {
      expect((await api.getOrder(own(order.id!, value))).status).toBe(expected);
    },
  );
}

g.testWith(
  'TC-ORD-GET-003',
  'A deleted order is gone (404)',
  'P1',
  { risks: ['R-09'] },
  async ({ api, order }) => {
    expect((await api.deleteOrder(order.id!)).status).toBe(200);
    expect((await api.getOrder(order.id!)).status).toBe(404);
  },
);

const d = cases({ level: 'L2', requirement: 'RQ-ORD-DEL', risks: ['R-09'] });

d.testWith(
  'TC-ORD-DEL-001',
  'Delete an existing order: 2xx without body, then 404 (any id)',
  'P0',
  { defects: ['DEF-034'] },
  async ({ api, order }) => {
    const r = await api.deleteOrder(order.id!);
    expect(r.status).toBeGreaterThanOrEqual(200);
    expect(r.status).toBeLessThan(300);
    expect(r.body).toBe('');
    expect((await api.getOrder(order.id!)).status).toBe(404);
  },
);

d.testWith(
  'TC-ORD-DEL-002',
  'Delete a non-existent order → 404 (declared by the contract)',
  'P1',
  { negative: true, known: ['DEF-011'] },
  async ({ api }) => {
    expect((await api.deleteOrder(MISSING_ID)).status).toBe(404);
  },
);

d.testWith(
  'TC-ORD-DEL-003',
  'Delete with a non-integer orderId → 400',
  'P1',
  { negative: true, risks: ['R-06'] },
  async ({ api }) => {
    expect((await api.deleteOrder('abc')).status).toBe(400);
  },
);
