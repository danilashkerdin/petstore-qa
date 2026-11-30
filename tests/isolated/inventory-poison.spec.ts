import { ORDER_STATUSES } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';
import type { PetstoreClient } from '../../src/qa/client.js';

/** Poison: orders with a missing (DEF-004) or non-enum (DEF-007) ``status`` break or pollute inventory.
 * Each case deletes the offending order so the container stays usable for the remaining ones. */
const t = cases({ level: 'L2', requirement: 'RQ-STATE-INT', risks: ['R-02'], poison: true });

const inventory = (api: PetstoreClient) => api.getInventory();

t.testWith(
  'TC-PSN-006',
  'Order without status keeps inventory available',
  'P0',
  { negative: true, known: ['DEF-004'] },
  async ({ api, ids }) => {
    const id = ids.next();
    try {
      await api.placeOrder({ id, petId: 1, quantity: 1 });
      expect((await inventory(api)).status).toBe(200);
    } finally {
      await api.deleteOrder(id);
    }
    expect((await inventory(api)).status).toBe(200);
  },
);

t.testWith(
  'TC-PSN-007',
  'Order with a non-enum status adds no junk inventory keys',
  'P1',
  { negative: true, known: ['DEF-007'] },
  async ({ api, ids }) => {
    const id = ids.next();
    try {
      await api.placeOrder({ id, petId: 1, quantity: 1, status: 'zzz' });
      for (const key of Object.keys((await inventory(api)).json()))
        expect([...ORDER_STATUSES]).toContain(key);
    } finally {
      await api.deleteOrder(id);
    }
  },
);

t.testWith(
  'TC-PSN-014',
  'Order with a non-enum status → 405 Invalid input',
  'P1',
  { negative: true, requirement: 'RQ-ORD-PLC', risks: ['R-02', 'R-06'], known: ['DEF-007'] },
  async ({ api, ids }) => {
    const id = ids.next();
    try {
      const r = await api.placeOrder({ id, petId: 1, quantity: 1, status: 'zzz' });
      expect([400, 405]).toContain(r.status);
    } finally {
      await api.deleteOrder(id);
    }
  },
);

t.test('TC-PSN-015', 'On a clean container the inventory keys are within the enum', 'P2', async ({ api }) => {
  for (const key of Object.keys((await inventory(api)).json())) expect([...ORDER_STATUSES]).toContain(key);
});
