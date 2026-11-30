import { XMLValidator } from 'fast-xml-parser';
import { JSON_TYPE, XML_TYPE, mediaType, type HttpResponse } from '../http.js';
import { Schemas, responseSchemaPointer } from './schemas.js';
import { operation, type JsonSchema } from './spec.js';

export const schemas = new Schemas();

const RFC3339 = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;
export const isRfc3339 = (v: string): boolean => RFC3339.test(v);

/** Declared response headers must be present and match their schema. */
export function headerViolations(
  headers: Headers,
  declared: Record<string, { schema?: JsonSchema }>,
): string[] {
  const out: string[] = [];
  for (const [name, spec] of Object.entries(declared)) {
    const value = headers.get(name);
    if (value === null) {
      out.push(`declared header '${name}' is missing`);
      continue;
    }
    const schema = spec.schema ?? {};
    if (schema.type === 'integer' && !/^-?\d+$/.test(value))
      out.push(`header '${name}'=${JSON.stringify(value)} is not an integer`);
    if (schema.format === 'date-time' && !isRfc3339(value))
      out.push(`header '${name}'=${JSON.stringify(value)} is not an RFC 3339 date-time`);
  }
  return out;
}

/** Well-formed XML + root element as declared by ``xml.name`` (arrays are not name-checked). */
export function xmlViolations(body: string, schema: JsonSchema | undefined): string[] {
  const wellFormed = XMLValidator.validate(body);
  if (wellFormed !== true) {
    return [`XML body is not well-formed: ${wellFormed.err.msg} (line ${wellFormed.err.line})`];
  }
  const resolved = resolveRef(schema);
  if (!resolved) return [];
  const name = (resolved.xml as { name?: string } | undefined)?.name;
  if (resolved.type === 'array' || !name || name.startsWith('#')) return [];
  const root = body.match(/<\s*([A-Za-z_][\w.-]*)/)?.[1];
  return root?.toLowerCase() === name.toLowerCase()
    ? []
    : [`XML root element is <${root}>, contract declares <${name}>`];
}

function resolveRef(schema: JsonSchema | undefined): JsonSchema | undefined {
  let s = schema;
  for (let i = 0; s?.$ref && i < 16; i++) {
    const ref = s.$ref as string;
    s = ref.startsWith('#/components/schemas/')
      ? schemas.ref(ref.slice('#/components/schemas/'.length))
      : undefined;
  }
  return s;
}

/** Everything in ``response`` that does not conform to the contract for ``method path`` (ADR-001). */
export function violations(response: HttpResponse, method: string, path: string): string[] {
  const op = operation(method, path);
  const label = `${op.key} → ${response.status}`;
  const numeric = op.declaredStatuses.filter((s) => /^\d+$/.test(s)).map(Number);
  if (!numeric.includes(response.status) && !op.declaredStatuses.includes('default')) {
    return [
      `${label}: status ${response.status} is not declared (declared: ${op.declaredStatuses.join(', ')})`,
    ];
  }
  const out: string[] = [];
  const content = op.response(response.status)?.content ?? {};
  const media = mediaType(response.headers.get('content-type'));
  if (Object.keys(content).length > 0) {
    if (!(media in content)) {
      out.push(
        `${label}: Content-Type '${media}' is not declared (declared for ${response.status}: ${Object.keys(content).join(', ')})`,
      );
    } else {
      const schema = op.responseSchema(response.status, media);
      if (media === JSON_TYPE && schema) {
        try {
          out.push(
            ...schemas
              .errors(JSON.parse(response.body), responseSchemaPointer(op, response.status, media))
              .map((e) => `${label}: ${e}`),
          );
        } catch {
          out.push(`${label}: body is not valid JSON_TYPE: ${response.body.slice(0, 200)}`);
        }
      } else if (media === XML_TYPE && schema) {
        out.push(...xmlViolations(response.body, schema).map((e) => `${label}: ${e}`));
      }
    }
  }
  out.push(
    ...headerViolations(response.headers, op.responseHeaders(response.status)).map((e) => `${label}: ${e}`),
  );
  return out;
}

export function assertConforms(response: HttpResponse, method: string, path: string): void {
  const found = violations(response, method, path);
  if (found.length > 0) {
    throw new Error(
      `${method.toUpperCase()} ${path} returned ${response.status} which does not conform to the contract:\n` +
        found.map((p) => `  - ${p}`).join('\n') +
        `\n\nResponse body: ${response.body.slice(0, 500)}`,
    );
  }
}
