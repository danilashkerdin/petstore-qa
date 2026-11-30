import { JSON_TYPE, XML_TYPE, mediaType, type HttpResponse } from '../http.js';
import { xmlViolations } from './oracle.js';

/** Body must match ``Content-Type`` (RFC 9110 §8.3): JSON_TYPE parses, XML_TYPE is well-formed. */
export function bodyViolations(r: HttpResponse): string[] {
  const label = `${r.status}`;
  const media = mediaType(r.headers.get('content-type'));
  const out: string[] = [];
  if (r.body && media === JSON_TYPE) {
    try {
      JSON.parse(r.body);
    } catch {
      out.push(
        `${label}: Content-Type is application/json but the body is not JSON_TYPE: ${JSON.stringify(r.body.slice(0, 80))}`,
      );
    }
  } else if (r.body && media === XML_TYPE) {
    out.push(...xmlViolations(r.body, undefined));
  }
  return out;
}

/** ``405`` must carry ``Allow`` (RFC 9110 §15.4.6); ``HEAD`` must not carry a body (§9.3.2). */
export function methodViolations(method: string, r: HttpResponse): string[] {
  const out: string[] = [];
  if (r.status === 405 && !r.headers.has('allow'))
    out.push(`${r.status}: 405 without an Allow header (RFC 9110 §15.4.6)`);
  if (method === 'HEAD' && r.body) out.push(`${r.status}: HEAD response carries a body (RFC 9110 §9.3.2)`);
  return out;
}

export function httpSemanticsViolations(method: string, r: HttpResponse): string[] {
  return [...bodyViolations(r), ...methodViolations(method, r)];
}

/** The service's de-facto error envelope ``{code: int, message: string}`` (not in the contract). */
export function errorSchemaErrors(body: string): string[] {
  let data: unknown;
  try {
    data = JSON.parse(body);
  } catch {
    return ['error body is not JSON'];
  }
  if (!data || typeof data !== 'object' || Array.isArray(data))
    return [`error body is ${typeof data}, expected object`];
  const o = data as Record<string, unknown>;
  const out: string[] = [];
  if (typeof o.code !== 'number') out.push("'code' must be a number");
  if (typeof o.message !== 'string') out.push("'message' must be a string");
  return out;
}
