import { request as nodeHttpRequest } from 'node:http';
import type { APIRequestContext } from '@playwright/test';
import { coverage } from './coverage.js';
import { settings } from './config.js';
import { JSON_TYPE, OCTET_TYPE, type HttpResponse } from './http.js';

export class ApiResponse implements HttpResponse {
  constructor(
    readonly status: number,
    readonly headers: Headers,
    readonly body: string,
    readonly url: string,
  ) {}

  /** Parsed JSON_TYPE body (throws when the body is not JSON_TYPE — use ``jsonSafe`` when it may be plain text). */
  json<T = Record<string, unknown>>(): T {
    return JSON.parse(this.body) as T;
  }
  get jsonSafe(): unknown {
    try {
      return JSON.parse(this.body) as unknown;
    } catch {
      return undefined;
    }
  }
}

export interface SendOptions {
  /** declared ``Content-Type`` of the body; ``null`` sends the body *without* the header (raw http) */
  contentType?: string | null;
  /** ``Accept`` header; ``null`` sends no ``Accept`` at all (raw http); default ``application/json`` */
  accept?: string | null;
  headers?: Record<string, string>;
  /** query parameters; arrays become repeated keys */
  params?: Record<string, string | string[]>;
}

export type Body = string | Buffer | Record<string, unknown> | unknown[] | null | undefined;

export interface ClientOptions {
  /** path prefix of the API (``/api/v3``); ``request()`` is relative to ``baseURL`` */
  apiPrefix?: string;
  /** origin for raw node:http requests (cases without ``Accept`` / ``Content-Type``) */
  baseUrl?: string;
  onExchange?: (response: ApiResponse, method: string, path: string) => Promise<void> | void;
  timeout?: number;
}

/** Typed client for the 19 contract operations on top of Playwright's ``APIRequestContext``. */
export class PetstoreClient {
  constructor(
    private readonly ctx: APIRequestContext,
    private readonly opts: ClientOptions = {},
  ) {}

  /** Request relative to ``baseURL``; returns the normalised response. */
  async request(
    method: string,
    path: string,
    o: SendOptions = {},
    body: Body = undefined,
  ): Promise<ApiResponse> {
    const url = new URL(path, 'http://x');
    for (const [k, v] of Object.entries(o.params ?? {}))
      for (const item of Array.isArray(v) ? v : [v]) url.searchParams.append(k, item);
    const target = url.pathname + url.search;
    const headers: Record<string, string> = { ...o.headers };
    const { data, contentType } = encode(body, o.contentType);
    if (contentType !== null) headers['content-type'] = contentType;
    if (o.accept !== null) headers.accept = o.accept ?? JSON_TYPE;
    // Playwright always adds a wildcard Accept and a default content type: cases that must send *no*
    // such header go through node:http instead.
    const raw = o.accept === null || (data !== undefined && o.contentType === null);
    const response = raw
      ? await rawRequest(
          method,
          (this.opts.baseUrl ?? settings.baseUrl).replace(/\/$/, '') + target,
          headers,
          data,
        )
      : await this.#playwright(method, target, headers, data);
    coverage.record(method, url.pathname);
    await this.opts.onExchange?.(response, method, url.pathname);
    return response;
  }

  async #playwright(
    method: string,
    target: string,
    headers: Record<string, string>,
    data: string | Buffer | undefined,
  ): Promise<ApiResponse> {
    const res = await this.ctx.fetch(target, {
      method,
      headers,
      data,
      timeout: this.opts.timeout,
      failOnStatusCode: false,
    });
    const raw = await res.body();
    return new ApiResponse(
      res.status(),
      new Headers(res.headersArray().map((h) => [h.name, h.value])),
      raw.toString('utf8'),
      res.url(),
    );
  }

  /** Request to an API path (``apiPrefix`` added). */
  api(method: string, path: string, o: SendOptions = {}, body: Body = undefined): Promise<ApiResponse> {
    return this.request(method, (this.opts.apiPrefix ?? '/api/v3') + path, o, body);
  }

  // ------------------------------------------------------------------ pet
  addPet(body: Body, o: SendOptions = {}) {
    return this.api('POST', '/pet', o, body);
  }
  updatePet(body: Body, o: SendOptions = {}) {
    return this.api('PUT', '/pet', o, body);
  }
  findPetsByStatus(statuses: string | string[] | null, o: SendOptions = {}) {
    return this.api('GET', '/pet/findByStatus', {
      ...o,
      params: { ...multi('status', statuses), ...o.params },
    });
  }
  findPetsByTags(tags: string | string[] | null, o: SendOptions = {}) {
    return this.api('GET', '/pet/findByTags', { ...o, params: { ...multi('tags', tags), ...o.params } });
  }
  getPet(id: number | bigint | string, o: SendOptions = {}) {
    return this.api('GET', `/pet/${pathParam(id)}`, o);
  }
  updatePetWithForm(id: number | bigint | string, o: SendOptions & { name?: string; status?: string } = {}) {
    const { name, status, ...rest } = o;
    return this.api('POST', `/pet/${pathParam(id)}`, {
      ...rest,
      params: { ...multi('name', name), ...multi('status', status), ...rest.params },
    });
  }
  deletePet(id: number | bigint | string, o: SendOptions & { apiKey?: string } = {}) {
    const { apiKey, ...rest } = o;
    return this.api(
      'DELETE',
      `/pet/${pathParam(id)}`,
      apiKey ? { ...rest, headers: { ...rest.headers, api_key: apiKey } } : rest,
    );
  }
  uploadImage(
    id: number | bigint | string,
    data: Buffer | null = PNG,
    o: SendOptions & { additionalMetadata?: string } = {},
  ) {
    const { additionalMetadata, ...rest } = o;
    return this.api(
      'POST',
      `/pet/${pathParam(id)}/uploadImage`,
      {
        contentType: OCTET_TYPE,
        ...rest,
        params: { ...multi('additionalMetadata', additionalMetadata), ...rest.params },
      },
      data,
    );
  }
  // ------------------------------------------------------------------ store
  getInventory(o: SendOptions = {}) {
    return this.api('GET', '/store/inventory', o);
  }
  placeOrder(body: Body, o: SendOptions = {}) {
    return this.api('POST', '/store/order', o, body);
  }
  getOrder(id: number | bigint | string, o: SendOptions = {}) {
    return this.api('GET', `/store/order/${pathParam(id)}`, o);
  }
  deleteOrder(id: number | bigint | string, o: SendOptions = {}) {
    return this.api('DELETE', `/store/order/${pathParam(id)}`, o);
  }
  // ------------------------------------------------------------------ user
  createUser(body: Body, o: SendOptions = {}) {
    return this.api('POST', '/user', o, body);
  }
  createUsersWithList(body: Body, o: SendOptions = {}) {
    return this.api('POST', '/user/createWithList', o, body);
  }
  login(username?: string, password?: string, o: SendOptions = {}) {
    return this.api('GET', '/user/login', {
      ...o,
      params: { ...multi('username', username), ...multi('password', password), ...o.params },
    });
  }
  logout(o: SendOptions = {}) {
    return this.api('GET', '/user/logout', o);
  }
  getUser(username: string, o: SendOptions = {}) {
    return this.api('GET', `/user/${pathParam(username)}`, o);
  }
  updateUser(username: string, body: Body, o: SendOptions = {}) {
    return this.api('PUT', `/user/${pathParam(username)}`, o, body);
  }
  deleteUser(username: string, o: SendOptions = {}) {
    return this.api('DELETE', `/user/${pathParam(username)}`, o);
  }
}

const PNG = Buffer.from('\x89PNG\r\n\x1a\n fake-image-payload \x00');

/** Encode a value as a single path segment (``a/b`` → ``a%2Fb``), as SDK generators do. */
export const pathParam = (v: number | bigint | string): string => encodeURIComponent(String(v));

function multi(name: string, values: string | string[] | null | undefined): Record<string, string[]> {
  if (values === null || values === undefined) return {};
  return { [name]: Array.isArray(values) ? values : [values] };
}

const rawJson = (string: string): unknown =>
  (JSON as unknown as { rawJSON: (s: string) => unknown }).rawJSON(string);

export const encode = (
  body: Body,
  contentType?: string | null,
): { data: string | Buffer | undefined; contentType: string | null } => {
  if (body === null || body === undefined) return { data: undefined, contentType: null };
  // raw text/buffer bodies declare JSON unless told otherwise; ``null`` sends no header at all
  if (typeof body === 'string' || Buffer.isBuffer(body))
    return { data: body, contentType: contentType === undefined ? JSON_TYPE : contentType };
  const type = contentType ?? JSON_TYPE;
  if ((type.split(';')[0] ?? '').trim() === 'application/x-www-form-urlencoded') {
    const form = new URLSearchParams();
    for (const [k, v] of Object.entries(body as Record<string, unknown>))
      if (v !== null && v !== undefined) form.append(k, String(v as string | number | bigint | boolean));
    return { data: form.toString(), contentType: type };
  }
  // BigInt values are embedded verbatim (JSON.rawJSON): int64 ids must not lose precision
  return {
    data: JSON.stringify(body, (_k, v: unknown) =>
      typeof v === 'bigint' ? rawJson(v.toString()) : (v as object),
    ),
    contentType: type,
  };
};

/** ``node:http`` request with *no* default headers (Playwright always sends a wildcard ``Accept``). */
export async function rawRequest(
  method: string,
  url: string,
  headers: Record<string, string> = {},
  body?: string | Buffer,
): Promise<ApiResponse> {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const req = nodeHttpRequest(
      { method, hostname: u.hostname, port: u.port, path: u.pathname + u.search, headers },
      (res) => {
        const chunks: Buffer[] = [];
        res.on('data', (c: Buffer) => chunks.push(c));
        res.on('end', () =>
          resolve(
            new ApiResponse(
              res.statusCode ?? 0,
              new Headers(res.headers as Record<string, string>),
              Buffer.concat(chunks).toString('utf8'),
              url,
            ),
          ),
        );
      },
    );
    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}
