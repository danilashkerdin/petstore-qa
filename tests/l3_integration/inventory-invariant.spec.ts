import * as fc from 'fast-check';
import type { AsyncCommand } from 'fast-check';
import type { PetstoreClient } from '../../src/qa/client.js';
import { randomInt } from 'node:crypto';
import { RunIds } from '../../src/qa/ids.js';
import { ORDER_STATUSES, makeOrder } from '../../src/qa/models.js';
import { cases, expect } from '../../src/qa/test.js';

/**
 * Stateful property-based check of the inventory invariant (I-1) with fast-check model-based testing:
 * random sequences of place / re-place (same id, new status or quantity) / delete are generated; after
 * every step `inventory[status] - baseline[status]` must equal the total quantity of the live orders.
 */
interface Model {
  api: PetstoreClient;
  ids: RunIds;
  baseline: Record<string, number>;
  live: Map<number, { status: string; quantity: number }>;
}

const inventory = async (m: Model): Promise<Record<string, number>> => (await m.api.getInventory()).json();
const checkInvariant = async (m: Model): Promise<void> => {
  const current = await inventory(m);
  for (const s of ORDER_STATUSES) {
    const expected = [...m.live.values()].filter((o) => o.status === s).reduce((n, o) => n + o.quantity, 0);
    expect((current[s] ?? 0) - (m.baseline[s] ?? 0)).toBe(expected);
  }
};

class Place implements AsyncCommand<Model, void> {
  constructor(
    readonly status: string,
    readonly quantity: number,
  ) {}
  check(): boolean {
    return true;
  }
  async run(m: Model): Promise<void> {
    const id = m.ids.next();
    const r = await m.api.placeOrder(makeOrder(id, 1, { status: this.status, quantity: this.quantity }));
    expect(r.status).toBe(200);
    m.live.set(id, { status: this.status, quantity: this.quantity });
    await checkInvariant(m);
  }
  toString = () => `place(${this.status}, ${this.quantity})`;
}
/** the n-th live order (mod size) — the generator picks an index, the model owns the real ids */
const liveId = (m: Model, n: number): number => [...m.live.keys()][n % m.live.size]!;

class Replace implements AsyncCommand<Model, void> {
  constructor(
    readonly index: number,
    readonly status: string,
    readonly quantity: number,
  ) {}
  check(m: Model): boolean {
    return m.live.size > 0;
  }
  async run(m: Model): Promise<void> {
    const id = liveId(m, this.index);
    expect(
      (await m.api.placeOrder(makeOrder(id, 1, { status: this.status, quantity: this.quantity }))).status,
    ).toBe(200);
    m.live.set(id, { status: this.status, quantity: this.quantity });
    await checkInvariant(m);
  }
  toString = () => `replace(#${this.index}, ${this.status}, ${this.quantity})`;
}
class Delete implements AsyncCommand<Model, void> {
  constructor(readonly index: number) {}
  check(m: Model): boolean {
    return m.live.size > 0;
  }
  async run(m: Model): Promise<void> {
    const id = liveId(m, this.index);
    expect((await m.api.deleteOrder(id)).status).toBe(200);
    m.live.delete(id);
    expect((await m.api.getOrder(id)).status).toBe(404);
    await checkInvariant(m);
  }
  toString = () => `delete(#${this.index})`;
}

const status = fc.constantFrom(...ORDER_STATUSES);
const quantity = fc.integer({ min: 1, max: 50 });
const index = fc.nat(15);

const t = cases({ level: 'L3', requirement: 'RQ-INV-GET', risks: ['R-02', 'R-15'] });

t.test(
  'TC-INT-009',
  'Inventory always equals Σ quantity of live orders (stateful, I-1)',
  'P1',
  async ({ api }) => {
    let model: Model;
    const commands = fc.commands(
      [
        fc.tuple(status, quantity).map(([s, q]) => new Place(s, q)),
        fc.tuple(index, status, quantity).map(([i, s, q]) => new Replace(i, s, q)),
        index.map((i) => new Delete(i)),
      ],
      { maxCommands: 10 },
    );
    await fc.assert(
      fc.asyncProperty(commands, async (cmds) => {
        model = {
          api,
          ids: new RunIds(randomInt(10_000_000, 100_000_000)),
          baseline: await (async () => (await api.getInventory()).json())(),
          live: new Map(),
        };
        await fc.asyncModelRun(() => ({ model, real: undefined }), cmds);
        // live orders read back unchanged
        for (const [id, stored] of [...model.live].slice(0, 3)) {
          const got = (await api.getOrder(id)).json();
          expect([got.status, got.quantity]).toEqual([stored.status, stored.quantity]);
        }
      }),
      { numRuns: 20 },
    );
    for (const id of model!.live.keys()) await api.deleteOrder(id);
  },
);
