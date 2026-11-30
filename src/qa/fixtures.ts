import { expect, request as pwRequest, test as base } from '@playwright/test';
import * as allure from 'allure-js-commons';
import { settings } from './config.js';
import { assertConforms } from './contract/index.js';
import { coverage } from './coverage.js';
import { PetstoreClient, type ApiResponse } from './client.js';
import { RunIds } from './ids.js';
import { makeOrder, makePet, makeUser, type Order, type Pet, type User } from './models.js';

export type Cleanup = (fn: () => Promise<unknown>) => void;
type Make<P, O> = (overrides?: O) => Promise<P>;
export type PetFactory = Make<Pet, Partial<Pet>>;
export type OrderFactory = (overrides: Partial<Order> & { petId: number | bigint }) => Promise<Order>;
export type UserFactory = Make<User, Partial<User>>;

export interface WorkerFixtures {
  /** fails fast when the service is not reachable */
  service: void;
  /** one monotonic id generator per worker (ADR-003): ids never restart within a run */
  ids: RunIds;
  /** writes this worker's API coverage part on exit */
  coverageSink: void;
}

export interface Fixtures {
  api: PetstoreClient;
  /** register a teardown callable (last registered runs first) */
  cleanup: Cleanup;
  petFactory: PetFactory;
  orderFactory: OrderFactory;
  userFactory: UserFactory;
  pet: Pet;
  order: Order;
  user: User;
}

/** Shared test values: ids that never exist, integer boundaries, sentinel for "the owned record". */
export const MISSING_ID = 9_876_543_210;
export const INT32_MAX = 2_147_483_647;
export const INT64_MAX = 9_223_372_036_854_775_807n; // BigInt: Number cannot represent int64 exactly
export const INT64_OVERFLOW = '9223372036854775808';
export const OWN = Symbol('own');
export const own = <V>(ownId: V, value: V | typeof OWN): V => (value === OWN ? ownId : value);

const formatExchange = (r: ApiResponse, method: string): string =>
  [
    `→ ${method} ${r.url}`,
    ...[...r.headers].map(([k, v]) => `${k}: ${v}`),
    '',
    `← ${r.status} · ${r.body.length} bytes`,
    ...[...r.headers].map(([k, v]) => `${k}: ${v}`),
    '',
    r.body.slice(0, 4000) + (r.body.length > 4000 ? '…' : ''),
  ].join('\n');

export const test = base.extend<Fixtures, WorkerFixtures>({
  service: [
    async ({}, use) => {
      const ctx = await pwRequest.newContext({ baseURL: settings.baseUrl });
      const res = await ctx.get(`${settings.apiPrefix}/pet/1`, { timeout: settings.timeoutMs });
      await ctx.dispose();
      if (res.status() !== 200)
        throw new Error(
          `Petstore at ${settings.baseUrl} is not healthy: GET /pet/1 → ${res.status()} (make up)`,
        );
      await use();
    },
    { scope: 'worker', auto: true }, // every worker: health check before the first test
  ],
  ids: [async ({}, use) => use(new RunIds()), { scope: 'worker' }],
  coverageSink: [
    async ({}, use, workerInfo) => {
      await use();
      coverage.flush('reports', String(workerInfo.workerIndex));
    },
    { scope: 'worker', auto: true }, // every worker: coverage part written on exit
  ],
  cleanup: async ({}, use) => {
    const fns: Array<() => Promise<unknown>> = [];
    await use((fn) => fns.push(fn));
    for (const fn of fns.reverse()) await fn().catch(() => undefined);
  },
  api: async ({ request }, use) => {
    const client = new PetstoreClient(request, {
      apiPrefix: settings.apiPrefix,
      baseUrl: settings.baseUrl,
      timeout: settings.timeoutMs,
      // every request/response pair lands in the Allure test (readable failures, no log digging)
      onExchange: async (r, m, p) =>
        allure.attachment(`${m} ${p} → ${r.status}`, formatExchange(r, m), 'text/plain'),
    });
    await use(client);
  },
  petFactory: async ({ api, ids, cleanup }, use) => {
    await use(async (overrides = {}) => {
      const pet = makePet(ids.next(), { name: ids.name('pet'), ...overrides });
      const r = await api.addPet(pet);
      if (r.status !== 200) throw new Error(`petFactory: addPet failed: ${r.status} ${r.body}`);
      cleanup(() => api.deletePet(pet.id!));
      return pet;
    });
  },
  pet: async ({ petFactory }, use) => use(await petFactory()),
  orderFactory: async ({ api, ids, cleanup }, use) => {
    await use(async (overrides) => {
      const order = makeOrder(ids.next(), overrides.petId, overrides);
      const r = await api.placeOrder(order);
      if (r.status !== 200) throw new Error(`orderFactory: placeOrder failed: ${r.status} ${r.body}`);
      cleanup(() => api.deleteOrder(order.id!));
      return order;
    });
  },
  order: async ({ orderFactory, pet }, use) => use(await orderFactory({ petId: pet.id! })),
  userFactory: async ({ api, ids, cleanup }, use) => {
    await use(async (overrides = {}) => {
      const { username = ids.username(), ...rest } = overrides;
      const user = makeUser(username, { id: ids.next(), ...rest });
      const r = await api.createUser(user);
      if (r.status !== 200) throw new Error(`userFactory: createUser failed: ${r.status} ${r.body}`);
      cleanup(() => api.deleteUser(user.username));
      return user;
    });
  },
  user: async ({ userFactory }, use) => use(await userFactory()),
});

export { expect } from '@playwright/test';

/** Inventory as a plain map, after checking that the response conforms to the contract. */
export const inventory = async (api: PetstoreClient): Promise<Record<string, number>> => {
  const r = await api.getInventory();
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/store/inventory');
  return r.json();
};

/** Change of one status counter between two snapshots (I-1: the inventory sums order quantities). */
export const delta = (
  before: Record<string, number>,
  after: Record<string, number>,
  status: string,
): number => (after[status] ?? 0) - (before[status] ?? 0);
