/**
 * Mutation control: prove the suite *fails* when the service misbehaves (negative control).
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
/** header names are compared case-insensitively; the literal is assembled to survive any re-casing */
const CT = ['content', 'type'].join('-');
const isDict = (v: unknown): v is Dict => typeof v === 'object' && v !== null && !Array.isArray(v);
const contentType = (r: Served): string =>
  Object.entries(r.headers).find(([k]) => k.toLowerCase() === CT)?.[1] ?? '';
const isJson = (r: Served): boolean => contentType(r).split(';')[0]?.trim() === 'application/json';
const isSuccess = (r: Served): boolean => r.status >= 200 && r.status < 300;
const setHeader = (r: Served, name: string, value: string): void => {
  r.headers = Object.fromEntries(
    Object.entries(r.headers).filter(([k]) => k.toLowerCase() !== name.toLowerCase()),
  );
  r.headers[name] = value;
};
const dropHeader = (r: Served, name: string): void => {
  r.headers = Object.fromEntries(
    Object.entries(r.headers).filter(([k]) => k.toLowerCase() !== name.toLowerCase()),
  );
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
  for (const key of ['name', 'status', 'quantity', 'username', 'code', 'message']) {
    if (key in o) {
      delete o[key];
      return;
    }
  }
  delete o[Object.keys(o)[0]!];
};
const wrongType = (o: Dict): void => {
  if ('id' in o) o.id = 'not-an-int';
  else o[Object.keys(o)[0]!] = 'mutated';
};
const enumViolation = (o: Dict): void => {
  if ('status' in o) o.status = 'mutated';
  else if ('complete' in o) o.complete = 'yes';
};

export const MUTATIONS: Mutation[] = [
  {
    name: 'drop-field',
    description: 'a field disappears from the payload',
    apply: (r) => editObject(r, dropOneField),
  },
  {
    name: 'wrong-type',
    description: 'a numeric field becomes a string',
    apply: (r) => editObject(r, wrongType),
  },
  {
    name: 'enum-violation',
    description: 'status is set outside the enum',
    apply: (r) => editObject(r, enumViolation),
  },
  {
    name: 'payload-shape',
    description: 'object ↔ array shape is swapped',
    apply: (r) => {
      const v: unknown = JSON.parse(r.body);
      r.body = JSON.stringify(isDict(v) ? [v] : Array.isArray(v) ? (v[0] ?? {}) : {});
    },
  },
  {
    name: 'status-500',
    description: 'successful responses become 500',
    apply: (r) => void (r.status = isSuccess(r) ? 500 : r.status),
  },
  {
    name: 'content-type-xml',
    description: 'JSON served as application/xml',
    apply: (r) => {
      if (isJson(r)) setHeader(r, CT, 'application/xml');
    },
  },
  {
    name: 'plain-text',
    description: 'plain text served as application/json',
    apply: (r) => {
      if (isJson(r)) r.body = 'ok';
    },
  },
  {
    name: 'drop-login-headers',
    description: 'X-Rate-Limit / X-Expires-After disappear',
    apply: (r) => {
      dropHeader(r, ['X', 'Rate', 'Limit'].join('-'));
      dropHeader(r, ['X', 'Expires', 'After'].join('-'));
    },
  },
];
export const CONTROL: Mutation = {
  name: 'none',
  description: 'control: proxy is transparent',
  apply: () => undefined,
};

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
      if (k.toLowerCase() !== 'host' && k.toLowerCase() !== 'connection' && v !== undefined)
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
      res.writeHead(502, { 'Content-Type': 'text/plain' });
      res.end(String(error));
    }
  }
}
