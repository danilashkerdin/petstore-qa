/**
 * OpenAPI-driven property-based fuzzing with fast-check (ADR-008).
 *
 * Request bodies and query parameters are generated from the contract schemas (positive generation),
 * with two controlled deviations that are known to be poorly validated by real services: optional
 * fields are sometimes omitted and enum values are sometimes replaced by a value outside the enum.
 * Every response is checked against the oracle. After every write the fuzzer also reads back a
 * record of the same area it owns (seed pet, inventory, seed user): a write that makes that read fail
 * or return an invalid record is reported as ``ST901`` against the write itself, and the 500s that
 * follow such a crash are not reported again (they are consequences, not findings).
 *
 * Findings are normalised to ``(check, METHOD path)`` and diffed against ``fuzz/baseline.json``
 * by ``scripts/fuzz.ts``. Run on a throw-away container: the requests mutate state.
 */
import { readFileSync } from 'node:fs';
import * as fc from 'fast-check';
import {
  operations,
  spec,
  type JsonSchema,
  type OpenApi,
  type Operation,
  type Parameter,
  REPO_ROOT,
} from './contract/spec.js';
import { schemas, violations } from './contract/oracle.js';
import { pointerEscape } from './contract/schemas.js';
import { JSON_TYPE, mediaType } from './http.js';
import { settings } from './config.js';
import { ApiResponse, encode, type Body } from './client.js';

export type CheckName =
  | 'ST101 server error'
  | 'ST103 undocumented status'
  | 'ST108 response violates schema'
  | 'ST109 body does not match Content-Type'
  | 'ST201 schema-violating request accepted'
  | 'ST202 schema-valid request rejected'
  | 'ST901 write breaks the store';

export interface Finding {
  check: CheckName;
  operation: string;
}
/** First request that produced a finding — enough to reproduce it by hand. */
export interface Example {
  method: string;
  url: string;
  body?: string;
  status?: number;
  response: string;
  /** for ST901: the read-back that failed after the write */
  readBack?: string;
}
export interface FuzzOptions {
  numRuns: number;
  seed: number;
}
export interface FuzzRun {
  findings: Map<string, Example>;
  examples: number;
  seed: number;
  /** fuzzer problems (not service findings): a bug here, or the service is unreachable */
  errors: string[];
}

export const findingKey = (f: Finding): string => `${f.check}|${f.operation}`;

// ----------------------------------------------------------------------------- schema → arbitrary
const MAX_ITEMS = 3;
const MAX_STRING = 24;
/** share of generated enum values that fall outside the enum (negative generation) */
const ENUM_VALID_WEIGHT = 3;
const ENUM_VIOLATION_WEIGHT = 1;

/** JSON Schema → fast-check arbitrary. ``document`` resolves ``$ref`` without re-reading the contract. */
export function arbitraryFromSchema(
  schema: JsonSchema | undefined,
  document: OpenApi,
  depth = 0,
): fc.Arbitrary<unknown> {
  if (!schema || depth > 6) return fc.constant(null);
  if (typeof schema.$ref === 'string') {
    const name = schema.$ref.replace(/^#\/components\/schemas\//, '');
    return arbitraryFromSchema(document.components.schemas[name], document, depth + 1);
  }
  if (Array.isArray(schema.enum)) {
    const values = schema.enum as string[];
    const outside = fc.string({ maxLength: 8 }).filter((s) => !values.includes(s));
    return fc.oneof(
      { arbitrary: fc.constantFrom(...values), weight: ENUM_VALID_WEIGHT },
      { arbitrary: outside, weight: ENUM_VIOLATION_WEIGHT },
    );
  }
  if (Array.isArray(schema.oneOf))
    return fc.oneof(
      ...(schema.oneOf as JsonSchema[]).map((s) => arbitraryFromSchema(s, document, depth + 1)),
    );
  if (Array.isArray(schema.anyOf))
    return fc.oneof(
      ...(schema.anyOf as JsonSchema[]).map((s) => arbitraryFromSchema(s, document, depth + 1)),
    );
  switch (schema.type) {
    case 'object': {
      const props = Object.entries((schema.properties ?? {}) as Record<string, JsonSchema>);
      const required = new Set(((schema.required as string[] | undefined) ?? []).map(String));
      const fields: [string, fc.Arbitrary<unknown>][] = props.map(([name, p]) => [
        name,
        required.has(name)
          ? arbitraryFromSchema(p, document, depth + 1)
          : fc.option(arbitraryFromSchema(p, document, depth + 1)),
      ]);
      return combine(fields, (v) => v !== null && v !== undefined);
    }
    case 'array':
      return fc.array(arbitraryFromSchema(schema.items as JsonSchema | undefined, document, depth + 1), {
        maxLength: MAX_ITEMS,
      });
    case 'integer':
    case 'number': {
      const limit = schema.format === 'int32' ? 2 ** 31 : 2 ** 52;
      const min = typeof schema.minimum === 'number' ? schema.minimum : -limit;
      const max = typeof schema.maximum === 'number' ? schema.maximum : limit - 1;
      return schema.type === 'integer'
        ? fc.integer({ min, max })
        : fc.double({ min, max, noNaN: true, noDefaultInfinity: true });
    }
    case 'boolean':
      return fc.boolean();
    case 'string':
      if (schema.format === 'date-time')
        return fc
          .date({ min: new Date('1970-01-01T00:00:00Z'), max: new Date('2100-01-01T00:00:00Z') })
          .map((d) => d.toISOString());
      if (schema.format === 'binary') return fc.string({ maxLength: MAX_STRING, unit: 'binary-ascii' });
      return fc.string({ maxLength: MAX_STRING });
    default:
      return fc.constant(null);
  }
}

/** Generate the named parts together and assemble them into a record, dropping the skipped ones. */
function combine(
  parts: [string, fc.Arbitrary<unknown>][],
  keep: (v: unknown) => boolean,
): fc.Arbitrary<Record<string, unknown>> {
  const arbs: fc.Arbitrary<unknown>[] = parts.map(([, a]) => a);
  return fc.tuple<unknown[]>(...arbs).map((values) => {
    const record: Record<string, unknown> = {};
    parts.forEach(([name], i) => {
      if (keep(values[i])) record[name] = values[i];
    });
    return record;
  });
}

const BODY = '$body';
const paramKey = (name: string): string => `$param:${name}`;

/** Body (as ``$body``) and query parameters (as ``$param:<name>``) of an operation, generated together. */
export function operationArbitrary(op: Operation, document: OpenApi): fc.Arbitrary<Record<string, unknown>> {
  const parts: [string, fc.Arbitrary<unknown>][] = [];
  const bodySchema = op.requestBody?.content[requestMedia(op)]?.schema;
  if (op.requestBody) parts.push([BODY, arbitraryFromSchema(bodySchema, document)]);
  for (const param of op.parameters(document.paths[op.path] ?? {})) {
    if (param.in !== 'query') continue;
    const arb = arbitraryFromSchema(param.schema, document);
    parts.push([paramKey(param.name), param.required ? arb : fc.option(arb)]);
  }
  return combine(parts, (v) => v !== null);
}

// ----------------------------------------------------------------------------- request
interface Prepared {
  url: string;
  data?: string | Buffer;
  headers?: Record<string, string>;
  /** ``undefined`` when the contract has no schema to validate the request against */
  valid?: boolean;
}

const requestMedia = (op: Operation): string =>
  op.requestMediaTypes.includes(JSON_TYPE) ? JSON_TYPE : (op.requestMediaTypes[0] ?? JSON_TYPE);
const requestSchemaPointer = (op: Operation): string =>
  `/paths/${pointerEscape(op.path)}/${op.method}/requestBody/content/${pointerEscape(requestMedia(op))}/schema`;

/** Path parameters are bound to the records the fuzzer owns; everything else comes from the generator. */
function prepare(
  op: Operation,
  generated: Record<string, unknown>,
  base: string,
  params: Parameter[],
): Prepared {
  const path = op.path
    .replace('{petId}', String(SEED.petId))
    .replace('{orderId}', String(SEED.orderId))
    .replace('{username}', SEED.username);
  const query = new URLSearchParams();
  for (const param of params) {
    const value = generated[paramKey(param.name)];
    if (value !== undefined)
      for (const v of Array.isArray(value) ? value : [value]) query.append(param.name, String(v));
  }
  const url = `${base}${path}${query.size ? `?${query.toString()}` : ''}`;
  const headers: Record<string, string> = { accept: JSON_TYPE };
  let valid: boolean | undefined;
  let data: string | Buffer | undefined;
  if (op.requestBody) {
    const media = requestMedia(op);
    data = encode(generated[BODY] as Body, media).data;
    headers['Content-Type'] = media;
    valid = schemas.errors(generated[BODY], requestSchemaPointer(op)).length === 0;
  }
  return { url, data, headers, valid };
}

async function send(method: string, p: Prepared): Promise<ApiResponse> {
  const response = await fetch(p.url, { method: method.toUpperCase(), headers: p.headers, body: p.data });
  const headers = new Headers();
  response.headers.forEach((v, k) => headers.set(k, v));
  return new ApiResponse(response.status, headers, await response.text(), p.url);
}

const example = (method: string, p: Prepared, r: ApiResponse): Example => ({
  method: method.toUpperCase(),
  url: p.url,
  body: p.data?.toString(),
  status: r.status,
  response: r.body.slice(0, 200),
});

// ----------------------------------------------------------------------------- checks
const isJson = (body: string): boolean => {
  try {
    JSON.parse(body);
    return true;
  } catch {
    return false;
  }
};

/** ``cascade``: the area's read-back already fails with 5xx, so a 5xx here is a consequence of ST901. */
function checksFor(r: ApiResponse, op: Operation, p: Prepared, cascade: boolean): Finding[] {
  if (cascade && r.status >= 500) return [];
  const out: Finding[] = [];
  const add = (check: CheckName): void => {
    out.push({ check, operation: op.key });
  };
  const declared = op.declaredStatuses.map(String);
  const statusDeclared = declared.includes(String(r.status)) || declared.includes('default');
  const ok = r.status >= 200 && r.status < 300;
  if (r.status >= 500) add('ST101 server error');
  // a 5xx is never declared by this contract: it is ST101, not an ST103 on top
  if (!statusDeclared && r.status < 500) add('ST103 undocumented status');
  if (ok && statusDeclared && violations(r, op.method, op.path).length > 0)
    add('ST108 response violates schema');
  if (ok && mediaType(r.headers.get('content-type')) === JSON_TYPE && !isJson(r.body))
    add('ST109 body does not match Content-Type');
  if (ok && p.valid === false) add('ST201 schema-violating request accepted');
  // GET /user/login legitimately answers 400 to a well-formed request (unknown credentials)
  if (
    (r.status === 400 || r.status === 405) &&
    p.valid !== false &&
    (op.requestBody !== undefined || op.method !== 'get')
  )
    add('ST202 schema-valid request rejected');
  return out;
}

// ----------------------------------------------------------------------------- run
const SEED = { petId: 9_100_000_001, orderId: 9_100_000_002, username: 'qa_fuzz_user' };
/** a record of every area that the fuzzer owns and reads back after each write (concrete path + contract template) */
interface ReadBack {
  /** concrete path of the owned record */
  path: string;
  /** contract path, for the oracle */
  template: string;
  /** status a healthy store must answer (200: the record itself, checked against the contract) */
  expect: number;
}
const READ_BACK: Record<string, ReadBack> = {
  pet: { path: `/pet/${SEED.petId}`, template: '/pet/{petId}', expect: 200 },
  store: { path: '/store/inventory', template: '/store/inventory', expect: 200 },
  // existing users stay readable after DEF-001 poisons the store — a lookup of an unknown user is the tell
  user: { path: '/user/qa_fuzz_missing', template: '/user/{username}', expect: 404 },
};
const WRITES = new Set(['post', 'put', 'patch']);
const RANK: Record<string, number> = { get: 0, head: 0, options: 0, post: 1, put: 1, patch: 1, delete: 2 };

/** Reads first, then writes, then deletes: a state-breaking write must not mask the findings of the reads. */
const ordered = (ops: Operation[]): Operation[] =>
  ops.sort((a, b) => (RANK[a.method] ?? 1) - (RANK[b.method] ?? 1));

async function seedRecords(base: string): Promise<void> {
  const json = (path: string, body: unknown): Promise<Response> =>
    fetch(`${base}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': JSON_TYPE },
      body: JSON.stringify(body),
    });
  await json('/pet', { id: SEED.petId, name: 'fuzz-pet', photoUrls: [] });
  await json('/store/order', {
    id: SEED.orderId,
    petId: SEED.petId,
    quantity: 1,
    status: 'placed',
    complete: false,
  });
  await json('/user', { id: 9_100_000_003, username: SEED.username, firstName: 'Fuzz' });
}

/** Read back the owned record of an area: healthy iff it answers ``expect`` (200 responses must conform to the contract). */
async function readBack(
  probe: ReadBack,
  base: string,
): Promise<{ ok: boolean; status: number; detail: string }> {
  const r = await send('get', { url: `${base}${probe.path}`, headers: { accept: JSON_TYPE } });
  const problems = r.status === 200 && probe.expect === 200 ? violations(r, 'get', probe.template) : [];
  const detail =
    r.status === probe.expect ? problems.join('; ') || 'ok' : `status ${r.status}, expected ${probe.expect}`;
  return {
    ok: r.status === probe.expect && problems.length === 0,
    status: r.status,
    detail: `${probe.path} → ${detail} ${r.body.slice(0, 120)}`,
  };
}

const describe = (error: unknown): string => (error instanceof Error ? error.message : 'non-error thrown');

/** Every operation (reads → writes → deletes) ``numRuns`` times with generated inputs. */
export async function runFuzz(opts: FuzzOptions): Promise<FuzzRun> {
  const document = spec();
  const base = settings.baseUrl.replace(/\/$/, '') + settings.apiPrefix;
  try {
    await seedRecords(base);
  } catch (error) {
    // the seed requests are the first ones: a failure here means the service is not up
    throw new Error(`cannot reach the service at ${base}: ${describe(error)}`, { cause: error });
  }
  const findings = new Map<string, Example>();
  const record = (f: Finding, e: Example): void => {
    if (!findings.has(findingKey(f))) findings.set(findingKey(f), e);
  };
  const errors: string[] = [];
  /** areas whose read-back failed after a write … */
  const broken = new Set<string>();
  /** … with a 5xx (the service itself is down for that area: later 5xx are consequences) */
  const crashed = new Set<string>();
  let examples = 0;
  for (const op of ordered(operations())) {
    if (op.operationId === 'logoutUser') continue; // no inputs to generate; covered by L2
    const params = op.parameters(document.paths[op.path] ?? {});
    const area = op.tag;
    const watch = READ_BACK[area] !== undefined && WRITES.has(op.method);
    const property = fc.asyncProperty(operationArbitrary(op, document), async (generated) => {
      const p = prepare(op, generated, base, params);
      try {
        const r = await send(op.method, p);
        examples++;
        for (const f of checksFor(r, op, p, crashed.has(area))) record(f, example(op.method, p, r));
        if (watch && !broken.has(area)) {
          const read = await readBack(READ_BACK[area]!, base);
          if (!read.ok) {
            broken.add(area);
            if (r.status >= 500 || read.status >= 500) crashed.add(area);
            record(
              { check: 'ST901 write breaks the store', operation: op.key },
              { ...example(op.method, p, r), readBack: read.detail },
            );
          }
        }
      } catch (error) {
        errors.push(`${op.key}: ${describe(error)}`);
      }
    });
    await fc.assert(property, { numRuns: opts.numRuns, seed: opts.seed });
  }
  return { findings, examples, seed: opts.seed, errors };
}

// ----------------------------------------------------------------------------- baseline
/** A known finding: every entry names its defect card(s) or explains itself (``note``). */
export interface BaselineEntry extends Finding {
  defects: string[];
  note: string;
}
export interface Baseline {
  _comment: string;
  seed: number;
  runs: number;
  findings: BaselineEntry[];
}
export const BASELINE_PATH = `${REPO_ROOT}fuzz/baseline.json`;
export const loadBaseline = (): Baseline => JSON.parse(readFileSync(BASELINE_PATH, 'utf8')) as Baseline;

export interface BaselineDiff {
  run: FuzzRun;
  baseline: Baseline;
  /** findings of this run that the baseline does not list — the service (or the fuzzer) changed */
  fresh: string[];
  /** baseline entries this run did not reproduce — information only */
  gone: string[];
  /** baseline entries without a defect card and without a note */
  unannotated: string[];
}

/** Run the fuzzer with the baseline's seed and number of runs (or the overrides) and diff the findings. */
export async function fuzzAgainstBaseline(
  overrides: { runs?: number; seed?: number } = {},
): Promise<BaselineDiff> {
  const baseline = loadBaseline();
  const run = await runFuzz({
    numRuns: overrides.runs ?? baseline.runs,
    seed: overrides.seed ?? baseline.seed,
  });
  const known = new Set(baseline.findings.map(findingKey));
  return {
    run,
    baseline,
    fresh: [...run.findings.keys()].filter((k) => !known.has(k)).sort(),
    gone: [...known].filter((k) => !run.findings.has(k)).sort(),
    unannotated: baseline.findings.filter((e) => e.defects.length === 0 && !e.note).map(findingKey),
  };
}

/** Human-readable diff with a reproducible example for every new finding. */
export function formatDiff(diff: BaselineDiff): string {
  const { run, fresh, gone, unannotated } = diff;
  const lines = [
    `examples=${run.examples} findings=${run.findings.size} baseline=${diff.baseline.findings.length} new=${fresh.length} gone=${gone.length} seed=${run.seed}`,
  ];
  for (const key of fresh) {
    const e = run.findings.get(key);
    const response = JSON.stringify(e?.response);
    lines.push(
      `  NEW  ${key}`,
      `         ${e?.method} ${e?.url}${e?.body ? ` body=${e.body}` : ''}`,
      `         → ${e?.status} ${response}`,
    );
    if (e?.readBack) lines.push(`         read-back: ${e.readBack}`);
  }
  for (const key of gone) lines.push(`  gone ${key}`);
  for (const key of unannotated) lines.push(`  UNANNOTATED ${key}`);
  for (const error of run.errors) lines.push(`  FUZZ ERROR ${error}`);
  return lines.join('\n');
}
