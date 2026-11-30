import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import Ajv4 from 'ajv-draft-04';
import openapiSchemas from '@apidevtools/openapi-schemas';
import { fileURLToPath } from 'node:url';

export const REPO_ROOT = fileURLToPath(new URL('../../../', import.meta.url));
export const CONTRACT_PATH = process.env.PETSTORE_CONTRACT_PATH ?? `${REPO_ROOT}contract/openapi.json`;
/** sha256 of the frozen contract; bump it only together with an intentional snapshot update. */
export const EXPECTED_SHA256 = 'db117c373efb193628a3260a0aadfa05a2947f1d64f142a575e228639af183dd';

export const HTTP_METHODS = new Set(['get', 'put', 'post', 'delete', 'patch', 'head', 'options', 'trace']);

export interface OpenApi {
  openapi: string;
  info: { title: string; version: string };
  paths: Record<string, Record<string, OperationSpec>>;
  components: { schemas: Record<string, JsonSchema>; securitySchemes: Record<string, unknown> };
  security?: SecurityRequirement[];
}
export type JsonSchema = Record<string, unknown> & { [k: string]: unknown };
export type SecurityRequirement = Record<string, string[]>;
export interface Parameter {
  name: string;
  in: string;
  required?: boolean;
  schema?: JsonSchema;
}
export interface OperationSpec {
  operationId: string;
  tags: string[];
  summary?: string;
  description?: string;
  parameters?: Parameter[];
  requestBody?: { required?: boolean; content: Record<string, { schema?: JsonSchema }> };
  responses: Record<string, ResponseObject>;
  security?: SecurityRequirement[];
}
export interface ResponseObject {
  description: string;
  content?: Record<string, { schema?: JsonSchema }>;
  headers?: Record<string, { schema?: JsonSchema; required?: boolean }>;
}

export const specBytes = (): Buffer => readFileSync(CONTRACT_PATH);
export const spec = (): OpenApi => JSON.parse(specBytes().toString('utf8')) as OpenApi;

export function sha256Hex(data: Buffer | string): string {
  return createHash('sha256').update(data).digest('hex');
}

export function validateSpec(document: unknown): string[] {
  // the OpenAPI 3.0 document schema is JSON Schema draft-04 → ajv-draft-04
  const validate = new Ajv4({ allErrors: true, strict: false, validateFormats: false }).compile(
    openapiSchemas.v3 as JsonSchema,
  );
  if (validate(document)) return [];
  return (validate.errors ?? []).map((e) => `${e.instancePath} ${e.message ?? ''}`.trim());
}

/** One contract operation with the accessors the oracle needs. */
export class Operation {
  constructor(
    readonly method: string,
    readonly path: string,
    readonly raw: OperationSpec,
  ) {}

  get key(): string {
    return `${this.method.toUpperCase()} ${this.path}`;
  }
  get operationId(): string {
    return this.raw.operationId;
  }
  get tag(): string {
    return this.raw.tags[0] ?? '';
  }
  get declaredStatuses(): string[] {
    return Object.keys(this.raw.responses);
  }
  response(status: number | string): ResponseObject | undefined {
    const key = String(status);
    return this.raw.responses[key] ?? this.raw.responses['default'];
  }
  responseSchema(status: number | string, media: string): JsonSchema | undefined {
    return this.response(status)?.content?.[media]?.schema;
  }
  responseHeaders(status: number | string): Record<string, { schema?: JsonSchema }> {
    return this.response(status)?.headers ?? {};
  }
  get requestBody(): OperationSpec['requestBody'] {
    return this.raw.requestBody;
  }
  get bodyRequired(): boolean {
    return this.raw.requestBody?.required === true;
  }
  get requestMediaTypes(): string[] {
    return Object.keys(this.raw.requestBody?.content ?? {});
  }
  get requiredSchemes(): string[] {
    const sec = this.raw.security ?? spec().security ?? [];
    return sec.flatMap((req) => Object.keys(req));
  }
  /** parameters declared on the operation and on the path item */
  parameters(pathItem?: Record<string, unknown>): Parameter[] {
    const own = this.raw.parameters ?? [];
    const inherited = (pathItem?.parameters as Parameter[] | undefined) ?? [];
    return [...inherited, ...own];
  }
}

export function operations(): Operation[] {
  const out: Operation[] = [];
  for (const [path, item] of Object.entries(spec().paths)) {
    for (const [method, raw] of Object.entries(item)) {
      if (HTTP_METHODS.has(method)) out.push(new Operation(method, path, raw));
    }
  }
  return out;
}

export function operation(method: string, path: string): Operation {
  const found = operations().find((op) => op.method === method.toLowerCase() && op.path === path);
  if (!found) throw new Error(`${method.toUpperCase()} ${path} is not in the contract`);
  return found;
}
