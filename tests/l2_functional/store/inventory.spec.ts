import { assertConforms } from '../../../src/qa/contract/index.js';
import type { PetstoreClient } from '../../../src/qa/client.js';
import { cases, expect } from '../../../src/qa/test.js';

const t = cases({ level: 'L2', requirement: 'RQ-INV-GET', risks: ['R-02'] });

/** I-1 (docs/03 §5): inventory = Σ quantity of orders per status — asserted as deltas, never totals. */
const inventory = async (api: PetstoreClient): Promise<Record<string, number>> => {
  const r = await api.getInventory();
  expect(r.status).toBe(200);
  assertConforms(r, 'get', '/store/inventory');
  return r.json();
};
const delta = (before: Record<string, number>, after: Record<string, number>, status: string): number =>
  (after[status] ?? 0) - (before[status] ?? 0);

t.test('TC-INV-001', 'Inventory: map status → integer with the enum keys', 'P0', async ({ api }) => {
  const inv = await inventory(api);
  expect(Object.keys(inv)).toEqual(expect.arrayContaining(['placed', 'approved', 'delivered']));
  for (const v of Object.values(inv)) expect(Number.isInteger(v)).toBe(true);
});

t.testWith(
  'TC-INV-002',
  'Placing an order adds its quantity to the status (I-1)',
  'P0',
  { risks: ['R-02', 'R-15'] },
  async ({ api, orderFactory, pet }) => {
    const before = await inventory(api);
    await orderFactory({ petId: pet.id!, quantity: 3, status: 'approved' });
    expect(delta(before, await inventory(api), 'approved')).toBe(3);
  },
);

t.testWith(
  'TC-INV-003',
  'Deleting the order subtracts its quantity (I-1)',
  'P1',
  { defects: ['DEF-031'] },
  async ({ api, orderFactory, pet }) => {
    const order = await orderFactory({ petId: pet.id!, quantity: 2, status: 'delivered' });
    const before = await inventory(api);
    expect((await api.deleteOrder(order.id!)).status).toBe(200);
    expect(delta(before, await inventory(api), 'delivered')).toBe(-2);
  },
);

t.test(
  'TC-INV-004',
  'Inventory stays consistent across a sequence of mixed orders',
  'P1',
  async ({ api, orderFactory, pet }) => {
    const before = await inventory(api);
    const placed = [
      await orderFactory({ petId: pet.id!, quantity: 1, status: 'placed' }),
      await orderFactory({ petId: pet.id!, quantity: 2, status: 'placed' }),
    ];
    await orderFactory({ petId: pet.id!, quantity: 5, status: 'approved' });
    const mid = await inventory(api);
    expect([delta(before, mid, 'placed'), delta(before, mid, 'approved')]).toEqual([3, 5]);
    expect((await api.deleteOrder(placed[0]!.id!)).status).toBe(200);
    const after = await inventory(api);
    expect([delta(before, after, 'placed'), delta(before, after, 'approved')]).toEqual([2, 5]);
  },
);
