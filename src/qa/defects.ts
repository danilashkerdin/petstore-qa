import { readdirSync, readFileSync } from 'node:fs';
import { parse } from 'yaml';
import { REPO_ROOT } from './contract/spec.js';

export const DEFECTS_DIR = `${REPO_ROOT}docs/defects`;
export const SEVERITIES = ['blocker', 'critical', 'major', 'minor'] as const;
export const PRIORITIES = ['P0', 'P1', 'P2', 'P3'] as const;
export const TYPES = ['implementation', 'contract'] as const;
export const STATUSES = ['open', 'in-progress', 'fixed', 'accepted-risk', 'rejected', 'closed'] as const;

export interface Defect {
  id: string;
  title: string;
  severity: (typeof SEVERITIES)[number];
  priority: (typeof PRIORITIES)[number];
  type: (typeof TYPES)[number];
  status: (typeof STATUSES)[number];
  zone: string;
  requirements: string[];
  foundBy: string[];
  issue: number;
  file: string;
  body: string;
}

export type Severity = Defect['severity'];

/** Parse one card (YAML front matter + markdown body); throws with a readable message when malformed. */
export function parseCard(text: string, file: string): Defect {
  const parts = text.split(/^---$/m);
  if (parts.length < 3 || parts[0]?.trim())
    throw new Error(`${file}: expected YAML front matter between '---' markers`);
  const meta = (parse(parts[1] ?? '') ?? {}) as Record<string, unknown>;
  const str = (k: string): string => {
    const v = meta[k];
    if (typeof v !== 'string' || !v) throw new Error(`${file}: front matter key '${k}' is required`);
    return v;
  };
  const id = str('id');
  const list = (k: string): string[] => (Array.isArray(meta[k]) ? (meta[k] as unknown[]).map(String) : []);
  const severity = str('severity') as Defect['severity'];
  const priority = str('priority') as Defect['priority'];
  const type = str('type') as Defect['type'];
  const status = str('status') as Defect['status'];
  if (!SEVERITIES.includes(severity))
    throw new Error(`${file}: severity must be one of ${SEVERITIES.join(', ')}`);
  if (!PRIORITIES.includes(priority))
    throw new Error(`${file}: priority must be one of ${PRIORITIES.join(', ')}`);
  if (!TYPES.includes(type)) throw new Error(`${file}: type must be one of ${TYPES.join(', ')}`);
  if (!STATUSES.includes(status)) throw new Error(`${file}: status must be one of ${STATUSES.join(', ')}`);
  if (!file.startsWith(`${id}-`)) throw new Error(`${file}: file name must start with '${id}-'`);
  return {
    id,
    title: str('title'),
    severity,
    priority,
    type,
    status,
    zone: str('zone'),
    requirements: list('requirements'),
    foundBy: list('found_by'),
    issue: Number(meta.issue ?? 0),
    file,
    body: parts.slice(2).join('---').trim(),
  };
}

let cache: Map<string, Defect> | undefined;

export function loadDefects(): Map<string, Defect> {
  cache ??= new Map(
    readdirSync(DEFECTS_DIR)
      .filter((f) => /^DEF-\d{3}-.*\.md$/.test(f))
      .sort()
      .map((file) => {
        const card = parseCard(readFileSync(`${DEFECTS_DIR}/${file}`, 'utf8'), file);
        return [card.id, card] as const;
      }),
  );
  return cache;
}

export const defect = (id: string): Defect | undefined => loadDefects().get(id);
export const isOpen = (d: Defect): boolean => d.status === 'open' || d.status === 'in-progress';

export function issueUrl(d: Defect, github: string): string {
  return d.issue ? `${github}/issues/${d.issue}` : `${github}/blob/main/docs/defects/${d.file}`;
}
