/**
 * Mutation control (ADR-009): prove the suite *fails* when the service misbehaves.
 * A reverse proxy sits between the tests and the real service and applies one ``Mutation`` to every
 * successful API response. The suite must go red for every mutation and stay green for ``none``.
 */
import {
  request as upstreamRequest,
  createServer,
  type IncomingMessage,
  type Server,
  type ServerResponse,
} from 'node:http';
import { operation } from './contract/spec.js';

export interface Served {
  status: number;
  headers: Record<string, string>;
  body: string;
}

export interface Mutation {
  name: string;
  description: string;
  apply: (r: Served) => void;
}

type Dict = Record<string, unknown>;

const CT = 'content-type';
const JSON_TYPE = 'application/json';
/** response headers the contract declares for `login`: read from the contract, not spelled here */
const LOGIN_HEADERS = Object.keys(operation('get', '/user/login').response(200)?.headers ?? {});

const sameName = (a: string, b: string): boolean => a.toLowerCase() === b.toLowerCase();
const isDict = (v: unknown): v is Dict => typeof v === 'object' && v !== null && !Array.isArray(v);
const media = (r: Served): string =>
  (Object.entries(r.headers).find(([k]) => sameName(k, CT))?.[1] ?? '').split(';')[0]?.trim() ?? '';
const isJson = (r: Served): boolean => media(r) === JSON_TYPE;
const isSuccess = (r: Served): boolean => r.status >= 200 && r.status < 300;
const dropHeader = (r: Served, name: string): void => {
  r.headers = Object.fromEntries(Object.entries(r.headers).filter(([k]) => !sameName(k, name)));
};
const setHeader = (r: Served, name: string, value: string): void => {
  dropHeader(r, name);
  r.headers[name] = value;
};

/** Apply ``edit`` to the body object (or the first element of an array body) and re-serialize. */
function editObject(r: Served, edit: (o: Dict) => void): void {
  const value: unknown = JSON.parse(r.body);
  const obj = isDict(value) ? value : Array.isArray(value) && isDict(value[0]) ? value[0] : undefined;
  if (!obj) {
    r.body = '{}';
    return;
  }
  edit(obj);
  r.body = JSON.stringify(value);
}

const dropOneField = (o: Dict): void => {
  const key =
    ['name', 'status', 'quantity', 'username', 'code', 'message'].find((k) => k in o) ?? Object.keys(o)[0];
  delete o[key!];
};
const wrongType = (o: Dict): void => {
  if ('id' in o) o.id = 'not-an-int';
  else o[Object.keys(o)[0]!] = 'mutated';
};
const enumViolation = (o: Dict): void => {
  if ('status' in o) o.status = 'mutated';
  else if ('complete' in o) o.complete = 'yes';
};
const swapShape = (r: Served): void => {
  const v: unknown = JSON.parse(r.body);
  r.body = JSON.stringify(isDict(v) ? [v] : Array.isArray(v) ? (v[0] ?? {}) : {});
};

const mutation = (name: string, description: string, apply: Mutation['apply']): Mutation => ({
  name,
  description,
  apply,
});

export const MUTATIONS: Mutation[] = [
  mutation('drop-field', 'a field disappears from the payload', (r) => editObject(r, dropOneField)),
  mutation('wrong-type', 'a numeric field becomes a string', (r) => editObject(r, wrongType)),
  mutation('enum-violation', 'status set outside the enum', (r) => editObject(r, enumViolation)),
  mutation('payload-shape', 'object ↔ array swapped', swapShape),
  mutation('status-500', 'successes become 500', (r) => {
    if (isSuccess(r)) r.status = 500;
  }),
  mutation('content-type-xml', 'JSON served as application/xml', (r) => {
    if (isJson(r)) setHeader(r, CT, 'application/xml');
  }),
  mutation('plain-text', 'plain text served as JSON', (r) => {
    if (isJson(r)) r.body = 'ok';
  }),
  mutation('drop-login-headers', 'login response headers dropped', (r) => {
    for (const name of LOGIN_HEADERS) dropHeader(r, name);
  }),
];
export const CONTROL: Mutation = mutation('none', 'control: proxy is transparent', () => undefined);

const HOP_BY_HOP = new Set([
  'host',
  'connection',
  'content-length',
  'transfer-encoding',
  'content-encoding',
  'accept-encoding',
  'keep-alive',
]);

function forward(
  url: string,
  method: string,
  headers: Record<string, string>,
  body: Buffer,
): Promise<Served> {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const req = upstreamRequest(
      {
        method,
        hostname: u.hostname,
        port: u.port,
        path: u.pathname + u.search,
        headers: { ...headers, 'accept-encoding': 'identity' },
      },
      (res) => {
        const chunks: Buffer[] = [];
        res.on('data', (c: Buffer) => chunks.push(c));
        res.on('end', () =>
          resolve({
            status: res.statusCode ?? 0,
            headers: Object.fromEntries(
              Object.entries(res.headers).map(([k, v]) => [k, Array.isArray(v) ? v.join(', ') : (v ?? '')]),
            ),
            body: Buffer.concat(chunks).toString('utf8'),
          }),
        );
      },
    );
    req.on('error', reject);
    if (body.length > 0) req.write(body);
    req.end();
  });
}

/** Reverse proxy on a random local port; ``mutate`` touches every successful ``/api/`` response. */
export async function mutationProxy(
  upstream: string,
  mutate: Mutation,
): Promise<{ url: string; close: () => Promise<void> }> {
  const base = upstream.replace(/\/$/, '');
  let server: Server;
  const listening = new Promise<string>((resolve) => {
    server = createServer((req: IncomingMessage, res) => {
      void handle(req, res);
    });
    server.listen(0, '127.0.0.1', () =>
      resolve(`http://127.0.0.1:${(server.address() as { port: number }).port}`),
    );
  });
  return {
    url: await listening,
    close: () =>
      new Promise<void>((resolve) => {
        server.close(() => resolve());
      }),
  };

  async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
    const chunks: Buffer[] = [];
    for await (const chunk of req) chunks.push(chunk as Buffer);
    const body = Buffer.concat(chunks);
    const headers: Record<string, string> = {};
    for (const [k, v] of Object.entries(req.headers))
      if (k !== 'host' && k !== 'connection' && v !== undefined)
        headers[k] = Array.isArray(v) ? v.join(', ') : v;
    try {
      // node:http (not fetch): fetch rejects TRACE, and we must forward every verb verbatim
      const served = await forward(base + (req.url ?? '/'), req.method ?? 'GET', headers, body);
      if ((req.url ?? '').includes('/api/') && isSuccess(served)) {
        try {
          mutate.apply(served);
        } catch {
          // not JSON / unexpected shape: leave the response untouched
        }
      }
      const out: Record<string, string> = {};
      for (const [k, v] of Object.entries(served.headers)) if (!HOP_BY_HOP.has(k.toLowerCase())) out[k] = v;
      res.writeHead(served.status, { ...out, 'content-length': String(Buffer.byteLength(served.body)) });
      res.end(served.body);
    } catch (error) {
      res.writeHead(502, { [CT]: 'text/plain' });
      res.end(String(error));
    }
  }
}
