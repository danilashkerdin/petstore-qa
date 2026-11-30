# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l2_functional/store/order.spec.ts >> TC-ORD-PLC-010 >> Form body without complete (optional field) never yields 5xx
- Location: src/qa/test.ts:177:7

# Error details

```
Error: expect(received).toBeLessThan(expected)

Expected: < 500
Received:   500
```

# Test source

```ts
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
  125 |     expect(r.status).toBeGreaterThanOrEqual(400);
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
> 169 |     expect(r.status).toBeLessThan(500);
      |                      ^ Error: expect(received).toBeLessThan(expected)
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
  226 |     'P0',
  227 |     { param: label, negative: true, risks: ['R-15', 'R-11'], defects: ['DEF-034'] },
  228 |     async ({ api, order }) => {
  229 |       expect((await api.getOrder(own(order.id!, value))).status).toBe(expected);
  230 |     },
  231 |   );
  232 | }
  233 | 
  234 | g.testWith(
  235 |   'TC-ORD-GET-003',
  236 |   'A deleted order is gone (404)',
  237 |   'P1',
  238 |   { risks: ['R-09'] },
  239 |   async ({ api, order }) => {
  240 |     expect((await api.deleteOrder(order.id!)).status).toBe(200);
  241 |     expect((await api.getOrder(order.id!)).status).toBe(404);
  242 |   },
  243 | );
  244 | 
  245 | const d = cases({ level: 'L2', requirement: 'RQ-ORD-DEL', risks: ['R-09'] });
  246 | 
  247 | d.testWith(
  248 |   'TC-ORD-DEL-001',
  249 |   'Delete an existing order: 2xx without body, then 404 (any id)',
  250 |   'P0',
  251 |   { defects: ['DEF-034'] },
  252 |   async ({ api, order }) => {
  253 |     const r = await api.deleteOrder(order.id!);
  254 |     expect(r.status).toBeGreaterThanOrEqual(200);
  255 |     expect(r.status).toBeLessThan(300);
  256 |     expect(r.body).toBe('');
  257 |     expect((await api.getOrder(order.id!)).status).toBe(404);
  258 |   },
  259 | );
  260 | 
  261 | d.testWith(
  262 |   'TC-ORD-DEL-002',
  263 |   'Delete a non-existent order → 404 (declared by the contract)',
  264 |   'P1',
  265 |   { negative: true, known: ['DEF-011'] },
  266 |   async ({ api }) => {
  267 |     expect((await api.deleteOrder(MISSING_ID)).status).toBe(404);
  268 |   },
  269 | );
```