# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/store/order.spec.ts >> TC-ORD-PLC-007 >> Negative quantity is rejected (domain rule: quantity ≥ 1)
- Location: src/qa/test.ts:157:7

# Error details

```
Error: expect(received).toBeGreaterThanOrEqual(expected)

Expected: >= 400
Received:    200
```

# Test source

```ts
  25  |   expect(r.status).toBe(200);
  26  |   return { r, body: r.json<OrderBody>() };
  27  | };
  28  | 
  29  | t.test(
  30  |   'TC-ORD-PLC-001',
  31  |   'Place a valid order: 200, body conforms, retrievable',
  32  |   'P0',
  33  |   async ({ api, pet, ids, cleanup }) => {
  34  |     const id = ids.next();
  35  |     cleanup(() => api.deleteOrder(id));
  36  |     const { r, body } = await place(api, pet.id!, id, { quantity: 2, shipDate: SHIP_DATE });
  37  |     assertConforms(r, 'post', '/store/order');
  38  |     expect(body.id).toBe(id);
  39  |     expect((await api.getOrder(id)).json()).toEqual(body);
  40  |   },
  41  | );
  42  | 
  43  | t.testWith(
  44  |   'TC-ORD-PLC-002',
  45  |   'Place an order with an XML body',
  46  |   'P1',
  47  |   { risks: ['R-16'] },
  48  |   async ({ api, pet, ids, cleanup }) => {
  49  |     const id = ids.next();
  50  |     cleanup(() => api.deleteOrder(id));
  51  |     const r = await api.placeOrder(xmlBody('Order', makeOrder(id, pet.id!, { complete: true })), {
  52  |       contentType: XML_TYPE,
  53  |     });
  54  |     expect(r.status).toBe(200);
  55  |     expect((await api.getOrder(id)).json<OrderBody>().complete).toBe(true);
  56  |   },
  57  | );
  58  | 
  59  | t.testWith(
  60  |   'TC-ORD-PLC-003',
  61  |   'Place an order with a form body',
  62  |   'P1',
  63  |   { risks: ['R-16'] },
  64  |   async ({ api, pet, ids, cleanup }) => {
  65  |     const id = ids.next();
  66  |     cleanup(() => api.deleteOrder(id));
  67  |     const form = { id, petId: pet.id, quantity: 4, status: 'placed', complete: 'true' };
  68  |     expect((await api.placeOrder(form, { contentType: 'application/x-www-form-urlencoded' })).status).toBe(
  69  |       200,
  70  |     );
  71  |     expect((await api.getOrder(id)).json<OrderBody>().quantity).toBe(4);
  72  |   },
  73  | );
  74  | 
  75  | t.test(
  76  |   'TC-ORD-PLC-004',
  77  |   'shipDate round-trips (RFC 3339, normalised to UTC)',
  78  |   'P2',
  79  |   async ({ api, pet, ids, cleanup }) => {
  80  |     const id = ids.next();
  81  |     cleanup(() => api.deleteOrder(id));
  82  |     expect(
  83  |       (await place(api, pet.id!, id, { shipDate: SHIP_DATE })).body.shipDate?.startsWith(
  84  |         '2026-05-05T10:00:00',
  85  |       ),
  86  |     ).toBe(true);
  87  |   },
  88  | );
  89  | 
  90  | t.testWith(
  91  |   'TC-ORD-PLC-005',
  92  |   'quantity int32 boundaries: max ok, max+1 → 400',
  93  |   'P2',
  94  |   { negative: true },
  95  |   async ({ api, pet, ids, cleanup }) => {
  96  |     const id = ids.next();
  97  |     cleanup(() => api.deleteOrder(id));
  98  |     expect((await place(api, pet.id!, id, { quantity: INT32_MAX })).body.quantity).toBe(INT32_MAX);
  99  |     expect((await api.placeOrder(makeOrder(ids.next(), pet.id!, { quantity: INT32_MAX + 1 }))).status).toBe(
  100 |       400,
  101 |     );
  102 |   },
  103 | );
  104 | 
  105 | t.testWith(
  106 |   'TC-ORD-PLC-006',
  107 |   'petId int64 max is accepted (boundary)',
  108 |   'P3',
  109 |   {},
  110 |   async ({ api, ids, cleanup }) => {
  111 |     const id = ids.next();
  112 |     cleanup(() => api.deleteOrder(id));
  113 |     const r = await place(api, INT64_MAX, id);
  114 |     expect(r.r.body).toContain('"petId":9223372036854775807');
  115 |   },
  116 | );
  117 | 
  118 | t.testWith(
  119 |   'TC-ORD-PLC-007',
  120 |   'Negative quantity is rejected (domain rule: quantity ≥ 1)',
  121 |   'P2',
  122 |   { negative: true, known: ['DEF-014'] },
  123 |   async ({ api, pet, ids }) => {
  124 |     const r = await api.placeOrder(makeOrder(ids.next(), pet.id!, { quantity: -5 }));
> 125 |     expect(r.status).toBeGreaterThanOrEqual(400);
      |                      ^ Error: expect(received).toBeGreaterThanOrEqual(expected)
  126 |     expect(r.status).toBeLessThan(500);
  127 |   },
  128 | );
  129 | 
  130 | t.test(
  131 |   'TC-ORD-PLC-008',
  132 |   'complete defaults to false when omitted',
  133 |   'P3',
  134 |   async ({ api, pet, ids, cleanup }) => {
  135 |     const id = ids.next();
  136 |     cleanup(() => api.deleteOrder(id));
  137 |     expect(
  138 |       (await api.placeOrder({ id, petId: pet.id, quantity: 1, status: 'placed' })).json<OrderBody>().complete,
  139 |     ).toBe(false);
  140 |   },
  141 | );
  142 | 
  143 | t.testWith(
  144 |   'TC-ORD-PLC-009',
  145 |   'Order without id is retrievable by the returned id',
  146 |   'P3',
  147 |   { risks: ['R-20'] },
  148 |   async ({ api, pet, cleanup }) => {
  149 |     const r = await api.placeOrder({ petId: pet.id, quantity: 1, status: 'placed' });
  150 |     expect(r.status).toBe(200);
  151 |     const returned = r.json<OrderBody>().id;
  152 |     cleanup(() => api.deleteOrder(returned));
  153 |     expect((await api.getOrder(returned)).json<OrderBody>().petId).toBe(pet.id);
  154 |   },
  155 | );
  156 | 
  157 | t.testWith(
  158 |   'TC-ORD-PLC-010',
  159 |   'Form body without complete (optional field) never yields 5xx',
  160 |   'P1',
  161 |   { negative: true, risks: ['R-07', 'R-16'], known: ['DEF-012'] },
  162 |   async ({ api, pet, ids, cleanup }) => {
  163 |     const id = ids.next();
  164 |     cleanup(() => api.deleteOrder(id));
  165 |     const r = await api.placeOrder(
  166 |       { id, petId: pet.id, quantity: 1, status: 'placed' },
  167 |       { contentType: 'application/x-www-form-urlencoded' },
  168 |     );
  169 |     expect(r.status).toBeLessThan(500);
  170 |   },
  171 | );
  172 | 
  173 | t.testWith(
  174 |   'TC-ORD-PLC-011',
  175 |   'Form body honours the supplied shipDate',
  176 |   'P3',
  177 |   { risks: ['R-23'], known: ['DEF-028'] },
  178 |   async ({ api, pet, ids, cleanup }) => {
  179 |     const id = ids.next();
  180 |     cleanup(() => api.deleteOrder(id));
  181 |     const form = { id, petId: pet.id, quantity: 1, status: 'placed', complete: 'true', shipDate: SHIP_DATE };
  182 |     const r = await api.placeOrder(form, { contentType: 'application/x-www-form-urlencoded' });
  183 |     expect(r.status).toBe(200);
  184 |     expect(r.json<OrderBody>().shipDate?.startsWith('2026-05-05T10:00:00')).toBe(true);
  185 |   },
  186 | );
  187 | 
  188 | t.testWith(
  189 |   'TC-ORD-PLC-012',
  190 |   'Two orders without id get distinct ids',
  191 |   'P3',
  192 |   { risks: ['R-20'], known: ['DEF-027'] },
  193 |   async ({ api, pet, cleanup }) => {
  194 |     const first = await api.placeOrder({ petId: pet.id, quantity: 1, status: 'placed' });
  195 |     const second = await api.placeOrder({ petId: pet.id, quantity: 7, status: 'placed' });
  196 |     const [a, b] = [first.json<OrderBody>(), second.json<OrderBody>()];
  197 |     for (const body of [a, b]) cleanup(() => api.deleteOrder(body.id));
  198 |     expect(a.id).not.toBe(b.id);
  199 |     expect((await api.getOrder(a.id)).json<OrderBody>().quantity).toBe(1);
  200 |   },
  201 | );
  202 | 
  203 | // ----------------------------------------------------------------------------- GET / DELETE /store/order/{orderId}
  204 | const ORDER_ID_CLASSES: [number | bigint | string | typeof OWN, number, string][] = [
  205 |   [OWN, 200, 'valid'],
  206 |   [MISSING_ID, 404, 'missing'],
  207 |   ['abc', 400, 'non-integer'],
  208 |   ['9223372036854775808', 400, 'int64-overflow'],
  209 |   [INT64_MAX, 404, 'int64-max'],
  210 |   [-1, 404, 'negative'],
  211 |   [0, 404, 'zero'],
  212 | ];
  213 | const g = cases({ level: 'L2', requirement: 'RQ-ORD-GET', risks: ['R-02'] });
  214 | 
  215 | g.test('TC-ORD-GET-001', 'Get an existing order: 200 with the stored body', 'P0', async ({ api, order }) => {
  216 |   const r = await api.getOrder(order.id!);
  217 |   expect(r.status).toBe(200);
  218 |   assertConforms(r, 'get', '/store/order/{orderId}');
  219 |   expect(r.json<OrderBody>().id).toBe(order.id);
  220 | });
  221 | 
  222 | for (const [value, expected, label] of ORDER_ID_CLASSES) {
  223 |   g.testWith(
  224 |     'TC-ORD-GET-002',
  225 |     'orderId equivalence classes and int64 boundaries',
```