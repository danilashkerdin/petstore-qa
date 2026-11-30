import Ajv from 'ajv';
import type { ValidateFunction } from 'ajv';
import addFormats from 'ajv-formats';
import type { JsonSchema, OpenApi } from './spec.js';
import { spec } from './spec.js';

const REF_PREFIX = '#/components/schemas/';

/** JSON-Schema (OpenAPI 3.0 dialect) validation with ``$ref`` resolved through ``$defs``. */
export class Schemas {
  readonly #ajv: Ajv;
  readonly #cache = new Map<string, ValidateFunction>();
  readonly #document: OpenApi;

  constructor(document: OpenApi = spec()) {
    this.#document = document;
    this.#ajv = new Ajv({ strict: false, allErrors: true });
    addFormats(this.#ajv);
  }

  /** Validator for the schema addressed by a JSON pointer (RFC 6901) into the contract. */
  validator(pointer: string): ValidateFunction {
    const cached = this.#cache.get(pointer);
    if (cached) return cached;
    {
      const schema = structuredClone(this.#at(pointer)) as JsonSchema;
      rewriteRefs(schema);
      schema.$defs = this.#definitions();
      const v = this.#ajv.compile(schema);
      this.#cache.set(pointer, v);
      return v;
    }
  }

  /** Human-readable problems of ``instance`` against the schema at ``pointer``. */
  errors(instance: unknown, pointer: string): string[] {
    const v = this.validator(pointer);
    if (v(instance)) return [];
    return (v.errors ?? []).map(
      (e) => `${(e.instancePath || '/').slice(1) || '<root>'}: ${e.message ?? 'invalid'}`,
    );
  }

  /** Component schema by name (``$ref`` target). */
  ref(name: string): JsonSchema | undefined {
    return this.#document.components.schemas[name];
  }

  #at(pointer: string): unknown {
    let node: unknown = this.#document;
    for (const raw of pointer.replace(/^\//, '').split('/')) {
      const token = raw.replace(/~1/g, '/').replace(/~0/g, '~');
      node = Array.isArray(node) ? node[Number(token)] : (node as Record<string, unknown>)[token];
    }
    return node;
  }

  #definitions(): Record<string, JsonSchema> {
    const defs = structuredClone(this.#document.components.schemas);
    for (const s of Object.values(defs)) rewriteRefs(s);
    return defs;
  }
}

export function pointerEscape(token: string): string {
  return token.replace(/~/g, '~0').replace(/\//g, '~1');
}

function rewriteRefs(node: unknown): void {
  if (Array.isArray(node)) {
    node.forEach(rewriteRefs);
    return;
  }
  if (node && typeof node === 'object') {
    for (const [k, v] of Object.entries(node)) {
      if (k === '$ref' && typeof v === 'string' && v.startsWith(REF_PREFIX)) {
        (node as Record<string, unknown>)[k] = `#/$defs/${v.slice(REF_PREFIX.length)}`;
      } else rewriteRefs(v);
    }
  }
}

/** Pointer of the response schema for an operation / status / media type. */
export function responseSchemaPointer(
  op: { path: string; method: string; raw: { responses: Record<string, unknown> } },
  status: number | string,
  media: string,
): string {
  const key = op.raw.responses[String(status)] ? String(status) : 'default';
  return `/paths/${pointerEscape(op.path)}/${op.method}/responses/${key}/content/${pointerEscape(media)}/schema`;
}
