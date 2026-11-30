/**
 * k6 load profile for Swagger Petstore (nightly smoke). Thresholds live in ./thresholds.json.
 *
 * Mix: 70 % getPetById, 15 % findByStatus, 10 % placeOrder, 5 % addPet. Writes use unique ids so
 * repeated runs never collide. Every request carries a `name` tag, so the k6 output has a row per operation.
 *
 * TypeScript source: bundle with `npm run build:load` (esbuild) before `k6 run load/petstore.bundle.js`.
 * Env: `BASE_URL` selects the service (default http://localhost:8080); `VUS` / `DURATION` override the profile
 * for quick local runs (the nightly run uses load/thresholds.json).
 */
import { check, sleep } from 'k6';
import http, { type Params } from 'k6/http';
import thresholds from './thresholds.json';

const API = `${__ENV.BASE_URL ?? 'http://localhost:8080'}/api/v3`;
const JSON_HEADERS: Params = { headers: { 'Content-Type': 'application/json' } };

let counter = 0;
/** unique across iterations, VUs and runs: ms timestamp × 1000 + VU × 100 000 + counter (fits int64) */
const nextId = (): number => Date.now() * 1000 + __VU * 100_000 + counter++;

const ok = (r: http.Response): boolean => r.status >= 200 && r.status < 300;

interface Step {
  name: string;
  weight: number;
  send: () => http.Response;
}

/** A request recipe with the `name` tag applied, so the k6 summary groups by operation. */
const step = (name: string, weight: number, send: (params: Params) => http.Response): Step => ({
  name,
  weight,
  send: () => send({ tags: { name } }),
});

/** One iteration = one request, chosen by weight (the weights must sum to 100). */
const MIX: Step[] = [
  step('GET /pet/{id}', 70, (p) => http.get(`${API}/pet/1`, p)),
  step('GET /pet/findByStatus', 15, (p) => http.get(`${API}/pet/findByStatus?status=available`, p)),
  step('POST /store/order', 10, (p) =>
    http.post(
      `${API}/store/order`,
      JSON.stringify({ id: nextId(), petId: 1, quantity: 1, status: 'placed', complete: false }),
      { ...JSON_HEADERS, ...p },
    ),
  ),
  step('POST /pet', 5, (p) =>
    http.post(
      `${API}/pet`,
      JSON.stringify({
        id: nextId(),
        name: 'load-doggie',
        photoUrls: ['https://example.com/d.jpg'],
        status: 'available',
      }),
      { ...JSON_HEADERS, ...p },
    ),
  ),
];

const pick = (roll: number): Step => {
  let cumulative = 0;
  for (const s of MIX) {
    cumulative += s.weight;
    if (roll < cumulative) return s;
  }
  return MIX[MIX.length - 1]!;
};

export const options = {
  scenarios: {
    // VUS / DURATION env override the profile for quick local runs (the nightly uses thresholds.json)
    smoke: {
      executor: 'constant-vus',
      vus: Number(__ENV.VUS ?? thresholds.vus),
      duration: __ENV.DURATION ?? thresholds.duration,
    },
  },
  // the two thresholds k6 can express natively — overall and per operation (the sub-metrics also give
  // scripts/check-load.ts a row per operation); the throughput floor is checked there as well
  thresholds: {
    http_req_duration: [`p(95)<${thresholds.p95_ms}`],
    http_req_failed: [`rate<${thresholds.error_rate_pct / 100}`],
    ...Object.fromEntries(
      MIX.flatMap((s) => [
        [`http_req_duration{name:${s.name}}`, [`p(95)<${thresholds.p95_ms}`]],
        [`http_req_failed{name:${s.name}}`, [`rate<${thresholds.error_rate_pct / 100}`]],
      ]),
    ),
  },
};

/** k6 writes this after the run: the raw metrics, consumed by scripts/check-load.ts. */
export function handleSummary(data: Record<string, unknown>): Record<string, string> {
  return { 'reports/k6-summary.json': JSON.stringify(data, null, 2) };
}

export default function (): void {
  const s = pick(Math.random() * 100);
  const r = s.send();
  check(r, { [`${s.name}: 2xx`]: () => ok(r) });
  if (!ok(r)) {
    const body = typeof r.body === 'string' ? r.body : '';
    console.warn(`${s.name} → ${r.status} ${body.slice(0, 160)}`);
  }
  // 0.1–0.5 s think time, as in the original Locust profile
  sleep(0.1 + Math.random() * 0.4);
}
