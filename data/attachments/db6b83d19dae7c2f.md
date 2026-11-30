# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: isolated/user-store-poison.spec.ts >> TC-PSN-004 >> updateUser with a body without username is rejected
- Location: src/qa/test.ts:157:7

# Error details

```
Error: userFactory: createUser failed: 500 {"code":500,"message":"There was an error processing your request. It has been logged (ID: d2f6490cfe1a3c86)"}
```

# Test source

```ts
  19  |   /** one monotonic id generator per worker (ADR-003): ids never restart within a run */
  20  |   ids: RunIds;
  21  |   /** writes this worker's API coverage part on exit */
  22  |   coverageSink: void;
  23  | }
  24  | 
  25  | export interface Fixtures {
  26  |   api: PetstoreClient;
  27  |   /** register a teardown callable (last registered runs first) */
  28  |   cleanup: Cleanup;
  29  |   petFactory: PetFactory;
  30  |   orderFactory: OrderFactory;
  31  |   userFactory: UserFactory;
  32  |   pet: Pet;
  33  |   order: Order;
  34  |   user: User;
  35  | }
  36  | 
  37  | /** Shared test values: ids that never exist, integer boundaries, sentinel for "the owned record". */
  38  | export const MISSING_ID = 9_876_543_210;
  39  | export const INT32_MAX = 2_147_483_647;
  40  | export const INT64_MAX = 9_223_372_036_854_775_807n; // BigInt: Number cannot represent int64 exactly
  41  | export const INT64_OVERFLOW = '9223372036854775808';
  42  | export const OWN = Symbol('own');
  43  | export const own = <V>(ownId: V, value: V | typeof OWN): V => (value === OWN ? ownId : value);
  44  | 
  45  | const formatExchange = (r: ApiResponse, method: string): string =>
  46  |   [
  47  |     `→ ${method} ${r.url}`,
  48  |     ...[...r.headers].map(([k, v]) => `${k}: ${v}`),
  49  |     '',
  50  |     `← ${r.status} · ${r.body.length} bytes`,
  51  |     ...[...r.headers].map(([k, v]) => `${k}: ${v}`),
  52  |     '',
  53  |     r.body.slice(0, 4000) + (r.body.length > 4000 ? '…' : ''),
  54  |   ].join('\n');
  55  | 
  56  | export const test = base.extend<Fixtures, WorkerFixtures>({
  57  |   service: [
  58  |     async ({}, use) => {
  59  |       const ctx = await pwRequest.newContext({ baseURL: settings.baseUrl });
  60  |       const res = await ctx.get(`${settings.apiPrefix}/pet/1`, { timeout: settings.timeoutMs });
  61  |       await ctx.dispose();
  62  |       if (res.status() !== 200)
  63  |         throw new Error(
  64  |           `Petstore at ${settings.baseUrl} is not healthy: GET /pet/1 → ${res.status()} (make up)`,
  65  |         );
  66  |       await use();
  67  |     },
  68  |     { scope: 'worker', auto: true }, // every worker: health check before the first test
  69  |   ],
  70  |   ids: [async ({}, use) => use(new RunIds()), { scope: 'worker' }],
  71  |   coverageSink: [
  72  |     async ({}, use, workerInfo) => {
  73  |       await use();
  74  |       coverage.flush('reports', String(workerInfo.workerIndex));
  75  |     },
  76  |     { scope: 'worker', auto: true }, // every worker: coverage part written on exit
  77  |   ],
  78  |   cleanup: async ({}, use) => {
  79  |     const fns: Array<() => Promise<unknown>> = [];
  80  |     await use((fn) => fns.push(fn));
  81  |     for (const fn of fns.reverse()) await fn().catch(() => undefined);
  82  |   },
  83  |   api: async ({ request }, use) => {
  84  |     const client = new PetstoreClient(request, {
  85  |       apiPrefix: settings.apiPrefix,
  86  |       baseUrl: settings.baseUrl,
  87  |       timeout: settings.timeoutMs,
  88  |       // every request/response pair lands in the Allure test (readable failures, no log digging)
  89  |       onExchange: async (r, m, p) =>
  90  |         allure.attachment(`${m} ${p} → ${r.status}`, formatExchange(r, m), 'text/plain'),
  91  |     });
  92  |     await use(client);
  93  |   },
  94  |   petFactory: async ({ api, ids, cleanup }, use) => {
  95  |     await use(async (overrides = {}) => {
  96  |       const pet = makePet(ids.next(), { name: ids.name('pet'), ...overrides });
  97  |       const r = await api.addPet(pet);
  98  |       if (r.status !== 200) throw new Error(`petFactory: addPet failed: ${r.status} ${r.body}`);
  99  |       cleanup(() => api.deletePet(pet.id!));
  100 |       return pet;
  101 |     });
  102 |   },
  103 |   pet: async ({ petFactory }, use) => use(await petFactory()),
  104 |   orderFactory: async ({ api, ids, cleanup }, use) => {
  105 |     await use(async (overrides) => {
  106 |       const order = makeOrder(ids.next(), overrides.petId, overrides);
  107 |       const r = await api.placeOrder(order);
  108 |       if (r.status !== 200) throw new Error(`orderFactory: placeOrder failed: ${r.status} ${r.body}`);
  109 |       cleanup(() => api.deleteOrder(order.id!));
  110 |       return order;
  111 |     });
  112 |   },
  113 |   order: async ({ orderFactory, pet }, use) => use(await orderFactory({ petId: pet.id! })),
  114 |   userFactory: async ({ api, ids, cleanup }, use) => {
  115 |     await use(async (overrides = {}) => {
  116 |       const { username = ids.username(), ...rest } = overrides;
  117 |       const user = makeUser(username, { id: ids.next(), ...rest });
  118 |       const r = await api.createUser(user);
> 119 |       if (r.status !== 200) throw new Error(`userFactory: createUser failed: ${r.status} ${r.body}`);
      |                                   ^ Error: userFactory: createUser failed: 500 {"code":500,"message":"There was an error processing your request. It has been logged (ID: d2f6490cfe1a3c86)"}
  120 |       cleanup(() => api.deleteUser(user.username));
  121 |       return user;
  122 |     });
  123 |   },
  124 |   user: async ({ userFactory }, use) => use(await userFactory()),
  125 | });
  126 | 
  127 | export { expect } from '@playwright/test';
  128 | 
  129 | /** Inventory as a plain map, after checking that the response conforms to the contract. */
  130 | export const inventory = async (api: PetstoreClient): Promise<Record<string, number>> => {
  131 |   const r = await api.getInventory();
  132 |   expect(r.status).toBe(200);
  133 |   assertConforms(r, 'get', '/store/inventory');
  134 |   return r.json();
  135 | };
  136 | 
  137 | /** Change of one status counter between two snapshots (I-1: the inventory sums order quantities). */
  138 | export const delta = (
  139 |   before: Record<string, number>,
  140 |   after: Record<string, number>,
  141 |   status: string,
  142 | ): number => (after[status] ?? 0) - (before[status] ?? 0);
  143 | 
```