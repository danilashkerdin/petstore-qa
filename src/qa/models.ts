/** Payload builders mirroring the contract schemas (docs/03 §3). Builders return plain objects so a
 * negative test can *delete* a field instead of sending ``null``. */
export const PET_STATUSES = ['available', 'pending', 'sold'] as const;
export const ORDER_STATUSES = ['placed', 'approved', 'delivered'] as const;

export type Dict = Record<string, unknown>;
export type Id = number | bigint | null;
export interface Pet extends Dict {
  id: Id;
  name: string;
  photoUrls: string[];
  status?: string;
}
export interface Order extends Dict {
  id: Id;
  petId: number | bigint;
  quantity: number;
  status: string;
  complete: boolean;
  shipDate?: string;
}
export interface User extends Dict {
  id: Id;
  username: string;
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  phone: string;
  userStatus: number;
}

export function makePet(id: Id, overrides: Partial<Pet> = {}): Pet {
  return {
    id,
    name: 'doggie',
    photoUrls: ['https://example.com/doggie.jpg'],
    status: 'available',
    ...overrides,
  };
}

export function makeOrder(id: Id, petId: number | bigint, overrides: Partial<Order> = {}): Order {
  return { id, petId, quantity: 1, status: 'placed', complete: false, ...overrides };
}

export function makeUser(username: string, overrides: Partial<User> = {}): User {
  return {
    id: null,
    username,
    firstName: 'QA',
    lastName: 'User',
    email: `${username}@example.com`,
    password: 'correct-horse-battery-staple',
    phone: '+1-555-0100',
    userStatus: 1,
    ...overrides,
  };
}

const LIST_ITEM: Record<string, string> = { photoUrls: 'photoUrl', tags: 'tag' };
const esc = (v: unknown): string =>
  String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/** XML body in the service's JAXB dialect: lists are wrapped, items are ``photoUrl`` / ``tag`` / ``item``. */
export function xmlBody(root: string, data: Dict): string {
  return `<${root}>${children(data)}</${root}>`;
}

function children(data: Dict): string {
  return Object.entries(data)
    .filter(([, v]) => v !== undefined && v !== null)
    .map(([k, v]) => {
      if (typeof v === 'bigint') return `<${k}>${v}</${k}>`;
      if (Array.isArray(v)) {
        const item = LIST_ITEM[k] ?? 'item';
        return `<${k}>${v.map((x) => (typeof x === 'object' ? `<${item}>${children(x as Dict)}</${item}>` : `<${item}>${esc(x)}</${item}>`)).join('')}</${k}>`;
      }
      if (typeof v === 'object' && v !== null) return `<${k}>${children(v as Dict)}</${k}>`;
      return `<${k}>${v === true ? 'true' : v === false ? 'false' : esc(v)}</${k}>`;
    })
    .join('');
}
