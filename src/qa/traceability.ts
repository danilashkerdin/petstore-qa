import { readFileSync } from 'node:fs';
import { operations, REPO_ROOT, type Operation } from './contract/spec.js';

/** operationId → requirement id (docs/03-risk-assessment.md §3). */
export const OPERATION_REQUIREMENTS: Record<string, string> = {
  addPet: 'RQ-PET-ADD',
  updatePet: 'RQ-PET-UPD',
  findPetsByStatus: 'RQ-PET-FBS',
  findPetsByTags: 'RQ-PET-FBT',
  getPetById: 'RQ-PET-GET',
  updatePetWithForm: 'RQ-PET-FRM',
  deletePet: 'RQ-PET-DEL',
  uploadFile: 'RQ-PET-UPL',
  getInventory: 'RQ-INV-GET',
  placeOrder: 'RQ-ORD-PLC',
  getOrderById: 'RQ-ORD-GET',
  deleteOrder: 'RQ-ORD-DEL',
  createUser: 'RQ-USR-CRT',
  createUsersWithListInput: 'RQ-USR-LST',
  loginUser: 'RQ-USR-LOG',
  logoutUser: 'RQ-USR-LGO',
  getUserByName: 'RQ-USR-GET',
  updateUser: 'RQ-USR-UPD',
  deleteUser: 'RQ-USR-DEL',
};

const ZONE_BY_TAG = { pet: 'Z3', store: 'Z1', user: 'Z2' } as const;

/** id → [title, zone, source] — quality attributes from docs/03 §3. */
export const QUALITY_REQUIREMENTS: Record<string, [string, string, string]> = {
  'RQ-SPEC-VALID': ['Frozen contract is a valid OpenAPI 3.0 document', 'Z4', 'ADR-001'],
  'RQ-SPEC-DRIFT': ['Deployed contract equals the frozen snapshot byte-for-byte', 'Z4', 'ADR-001'],
  'RQ-HTTP-SEM': ['RFC 9110: 405 + Allow, 415, body matches Content-Type, XML well-formed', 'Z4', 'RFC 9110'],
  'RQ-SEC-AUTHN': ['login rejects invalid credentials with 400', 'Z2', 'Contract loginUser'],
  'RQ-SEC-AUTHZ': [
    'Declared security schemes are enforced (401/403 without credentials)',
    'Z2',
    'Contract security',
  ],
  'RQ-SEC-DATA': [
    'No secrets or internals in responses (passwords, classes, temp paths)',
    'Z2',
    'OWASP ASVS V13/V14',
  ],
  'RQ-SEC-HDR': ['Security headers and restrictive CORS', 'Z4', 'OWASP Secure Headers'],
  'RQ-SEC-INJ': ['Resistance to XXE, SQL injection, stored XSS payloads', 'Z3', 'OWASP ASVS V5'],
  'RQ-ROB-5XX': ['No client input causes a 5xx', 'Z5', 'RFC 9110 §15.6.1'],
  'RQ-STATE-INT': ['No input makes the service unusable for other clients', 'Z1', 'ADR-003'],
};

export interface Requirement {
  id: string;
  title: string;
  zone: string;
  source: string;
  operationId?: string;
}

export function requirements(): Map<string, Requirement> {
  const out = new Map<string, Requirement>();
  for (const op of operations()) {
    const rq = OPERATION_REQUIREMENTS[op.operationId];
    if (!rq) throw new Error(`operation ${op.key} (${op.operationId}) has no requirement id`);
    out.set(rq, {
      id: rq,
      title: `${op.key} — ${op.raw.summary ?? op.operationId}`,
      zone: ZONE_BY_TAG[op.tag as keyof typeof ZONE_BY_TAG] ?? 'Z?',
      source: `Contract \`${op.operationId}\``,
      operationId: op.operationId,
    });
  }
  for (const [rq, [title, zone, source]] of Object.entries(QUALITY_REQUIREMENTS))
    out.set(rq, { id: rq, title, zone, source });
  return new Map([...out].sort(([a], [b]) => a.localeCompare(b)));
}

export function requirementFor(op: Operation | string): string {
  const id = typeof op === 'string' ? op : op.operationId;
  const rq = OPERATION_REQUIREMENTS[id];
  if (!rq) throw new Error(`unknown operationId ${id}`);
  return rq;
}

export function riskIds(): string[] {
  const text = readFileSync(`${REPO_ROOT}docs/03-risk-assessment.md`, 'utf8');
  return [...text.matchAll(/^\|\s*(R-\d{2})\s*\|/gm)].map((m) => m[1]!);
}

export function riskTitles(): Map<string, string> {
  const text = readFileSync(`${REPO_ROOT}docs/03-risk-assessment.md`, 'utf8');
  return new Map([...text.matchAll(/^\|\s*(R-\d{2})\s*\|\s*([^|]+?)\s*\|/gm)].map((m) => [m[1]!, m[2]!]));
}

/** Area (Allure suite, catalog section) by test directory: ``tests/l2_functional/pet`` → ``Pet``. */
const AREA: Record<string, string> = {
  l0_smoke: 'Smoke',
  l1_contract: 'Contract',
  l3_integration: 'Integration',
  security: 'Security',
  isolated: 'Isolated',
  nightly: 'Nightly',
  pet: 'Pet',
  store: 'Store',
  user: 'User',
};

/** Works for paths with and without the ``tests/`` prefix (Allure gets absolute ones, the catalog relative). */
export function areaOf(file: string): string {
  const parts = file.split(/[\\/]/);
  const i = parts.lastIndexOf('tests');
  return AREA[parts[i + 1] ?? ''] ?? AREA[parts[i + 2] ?? ''] ?? 'Other';
}
