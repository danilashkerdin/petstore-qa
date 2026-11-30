# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l1_contract/request-conformance.spec.ts >> TC-CON-014 [createUser:x-www-form-urlencoded] >> Every declared request media type is accepted with 2xx
- Location: src/qa/test.ts:159:7

# Error details

```
Error: expect(received).toBeLessThan(expected)

Expected: < 300
Received:   500
```

# Test source

```ts
  11  |   operationId: string;
  12  |   method: string;
  13  |   path: string;
  14  |   send: (c: Ctx, body: Body, contentType: string | null | undefined) => Promise<ApiResponse>;
  15  |   validBody: (c: Ctx) => Body;
  16  |   /** flat body suitable for form encoding; undefined when the contract does not declare the media type */
  17  |   formBody?: (c: Ctx) => Record<string, unknown>;
  18  |   /** XML root (class name) when XML is a declared request media type */
  19  |   xmlRoot?: string;
  20  | }
  21  | 
  22  | const OPS_LIST: RequestOp[] = [
  23  |   {
  24  |     operationId: 'addPet',
  25  |     method: 'post',
  26  |     path: '/pet',
  27  |     send: (c, b, ct) => c.api.addPet(b, { contentType: ct }),
  28  |     validBody: (c) => makePet(c.ids.next(), { name: c.ids.name('pet') }),
  29  |     formBody: (c) => ({ id: c.ids.next(), name: c.ids.name('form'), status: 'available' }),
  30  |     xmlRoot: 'Pet',
  31  |   },
  32  |   {
  33  |     operationId: 'updatePet',
  34  |     method: 'put',
  35  |     path: '/pet',
  36  |     send: (c, b, ct) => c.api.updatePet(b, { contentType: ct }),
  37  |     validBody: (c) => ({ ...c.pet, name: c.ids.name('updated') }),
  38  |     formBody: (c) => ({ id: c.pet.id, name: c.ids.name('updated'), status: 'available' }),
  39  |     xmlRoot: 'Pet',
  40  |   },
  41  |   {
  42  |     operationId: 'placeOrder',
  43  |     method: 'post',
  44  |     path: '/store/order',
  45  |     send: (c, b, ct) => c.api.placeOrder(b, { contentType: ct }),
  46  |     validBody: (c) => makeOrder(c.ids.next(), c.pet.id!, { complete: true }),
  47  |     formBody: (c) => ({ id: c.ids.next(), petId: c.pet.id, quantity: 1, status: 'placed', complete: 'true' }),
  48  |     xmlRoot: 'Order',
  49  |   },
  50  |   {
  51  |     operationId: 'createUser',
  52  |     method: 'post',
  53  |     path: '/user',
  54  |     send: (c, b, ct) => c.api.createUser(b, { contentType: ct }),
  55  |     validBody: (c) => makeUser(c.ids.username()),
  56  |     formBody: (c) => ({ id: c.ids.next(), username: c.ids.username(), firstName: 'Form' }),
  57  |     xmlRoot: 'User',
  58  |   },
  59  |   {
  60  |     operationId: 'updateUser',
  61  |     method: 'put',
  62  |     path: '/user/{username}',
  63  |     send: (c, b, ct) => c.api.updateUser(c.user.username, b, { contentType: ct }),
  64  |     validBody: (c) => ({ ...c.user, firstName: 'Updated' }),
  65  |     formBody: (c) => ({ id: c.user.id, username: c.user.username, firstName: 'Form' }),
  66  |     xmlRoot: 'User',
  67  |   },
  68  |   {
  69  |     operationId: 'createUsersWithListInput',
  70  |     method: 'post',
  71  |     path: '/user/createWithList',
  72  |     send: (c, b, ct) => c.api.createUsersWithList(b, { contentType: ct }),
  73  |     validBody: () => [makeUser('qa_list')],
  74  |   },
  75  |   {
  76  |     operationId: 'uploadFile',
  77  |     method: 'post',
  78  |     path: '/pet/{petId}/uploadImage',
  79  |     send: (c, b, ct) => c.api.uploadImage(c.pet.id!, b as Buffer | null, { contentType: ct ?? undefined }),
  80  |     validBody: () => PNG,
  81  |   },
  82  | ];
  83  | const OPS: Record<string, RequestOp> = Object.fromEntries(OPS_LIST.map((o) => [o.operationId, o]));
  84  | 
  85  | const FORM_DEFECT: Record<string, string> = { createUser: 'DEF-012', updateUser: 'DEF-012' };
  86  | 
  87  | const t = cases({ level: 'L1', requirement: 'RQ-SPEC-VALID', risks: ['R-16'] });
  88  | 
  89  | for (const [opId, op] of Object.entries(OPS)) {
  90  |   for (const media of operation(op.method, op.path).requestMediaTypes) {
  91  |     const defect = media === FORM_TYPE ? FORM_DEFECT[opId] : undefined;
  92  |     t.testWith(
  93  |       'TC-CON-014',
  94  |       'Every declared request media type is accepted with 2xx',
  95  |       'P0',
  96  |       { param: `${opId}:${media.split('/').pop()}`, known: defect ? [defect] : [] },
  97  |       async ({ api, ids, pet, user, cleanup }) => {
  98  |         const c: Ctx = { api, ids, pet, user } as Ctx;
  99  |         let body: Body;
  100 |         const ct: string | null | undefined = media;
  101 |         if (media === FORM_TYPE) body = op.formBody!(c);
  102 |         else if (media === 'application/xml')
  103 |           body = xmlBody(op.xmlRoot!, op.validBody(c) as Record<string, unknown>);
  104 |         else {
  105 |           body = op.validBody(c);
  106 |           if (op.operationId === 'createUsersWithListInput') cleanup(() => api.deleteUser('qa_list'));
  107 |         }
  108 |         const r = await op.send(c, body, ct);
  109 |         try {
  110 |           expect(r.status, `${opId} with ${media}: ${r.body}`).toBeGreaterThanOrEqual(200);
> 111 |           expect(r.status).toBeLessThan(300);
      |                            ^ Error: expect(received).toBeLessThan(expected)
  112 |         } finally {
  113 |           // delete what a 2xx may have created (only records this test owns)
  114 |           const id =
  115 |             r.jsonSafe && typeof r.jsonSafe === 'object' ? (r.jsonSafe as { id?: number }).id : undefined;
  116 |           if (op.operationId === 'addPet' && typeof id === 'number') await api.deletePet(id);
  117 |           if (op.operationId === 'placeOrder' && typeof id === 'number') await api.deleteOrder(id);
  118 |           if (op.operationId === 'createUser') await api.deleteUser((body as { username: string }).username);
  119 |         }
  120 |       },
  121 |     );
  122 |   }
  123 |   t.testWith(
  124 |     'TC-CON-015',
  125 |     'Undeclared request media type → 415 (RFC 9110 §15.5.16)',
  126 |     'P1',
  127 |     { param: opId, requirement: 'RQ-HTTP-SEM', risks: ['R-11', 'R-16'], defects: ['DEF-033'] },
  128 |     async ({ api, ids, pet, user }) => {
  129 |       const r = await op.send(
  130 |         { api, ids, pet, user } as Ctx,
  131 |         Buffer.from('not-a-known-format'),
  132 |         'text/plain',
  133 |       );
  134 |       expect(r.status).toBe(415);
  135 |       expect(errorSchemaErrors(r.body)).toEqual([]);
  136 |     },
  137 |   );
  138 |   const bodyRequired = operation(op.method, op.path).bodyRequired;
  139 |   t.testWith(
  140 |     'TC-CON-013',
  141 |     'Missing body: declared error for required bodies, never 5xx for optional ones',
  142 |     'P0',
  143 |     { param: opId, requirement: 'RQ-ROB-5XX', risks: ['R-07'], known: bodyRequired ? [] : ['DEF-012'] },
  144 |     async ({ api, ids, pet, user }) => {
  145 |       const r = await op.send({ api, ids, pet, user } as Ctx, null, null);
  146 |       expect(r.status, `${opId} without body`).toBeLessThan(500);
  147 |       if (bodyRequired) expect(r.status).toBeGreaterThanOrEqual(400);
  148 |     },
  149 |   );
  150 | }
  151 | 
  152 | for (const [opId, defect] of [
  153 |   ['addPet', undefined],
  154 |   ['updatePet', undefined],
  155 |   ['placeOrder', 'DEF-012'],
  156 |   ['createUser', 'DEF-012'],
  157 |   ['updateUser', 'DEF-012'],
  158 |   ['createUsersWithListInput', 'DEF-012'],
  159 | ] as const) {
  160 |   t.testWith(
  161 |     'TC-CON-012',
  162 |     'JSON null body is rejected with 4xx, never 5xx',
  163 |     'P1',
  164 |     { param: opId, requirement: 'RQ-ROB-5XX', risks: ['R-07'], known: defect ? [defect] : [] },
  165 |     async ({ api, ids, pet, user }) => {
  166 |       const r = await OPS[opId]!.send({ api, ids, pet, user } as Ctx, 'null', JSON_TYPE);
  167 |       expect(r.status).toBeGreaterThanOrEqual(400);
  168 |       expect(r.status).toBeLessThan(500);
  169 |     },
  170 |   );
  171 | }
  172 | 
```