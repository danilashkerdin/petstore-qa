import { mkdirSync, writeFileSync } from 'node:fs';
import { operations } from './contract/spec.js';
import { settings } from './config.js';
import { mediaType } from './http.js';

export interface CoverageReport {
  totalOperations: number;
  covered: number;
  percent: number;
  uncovered: string[];
  calls: Record<string, number>;
  unmatched: Record<string, number>;
}

/** Endpoint coverage: which contract operations a run exercised (ADR-006 in docs/02). */
class ApiCoverage {
  #calls = new Map<string, number>();
  #unmatched = new Map<string, number>();

  reset(): void {
    this.#calls.clear();
    this.#unmatched.clear();
  }

  record(method: string, path: string): void {
    const prefix = settings.apiPrefix;
    if (!path.startsWith(prefix)) {
      this.bump(this.#unmatched, `${method.toUpperCase()} ${path} (outside API)`);
      return;
    }
    const rel = path.slice(prefix.length) || '/';
    const op = operations().find(
      (o) =>
        o.method === method.toLowerCase() &&
        new RegExp('^' + o.path.replace(/\{[^/]+\}/g, '[^/]+') + '$').test(rel),
    );
    if (op) this.bump(this.#calls, op.key);
    else this.bump(this.#unmatched, `${method.toUpperCase()} ${rel}`);
  }

  private bump(map: Map<string, number>, key: string): void {
    map.set(key, (map.get(key) ?? 0) + 1);
  }

  snapshot(): CoverageReport {
    const covered = operations()
      .filter((o) => this.#calls.has(o.key))
      .map((o) => o.key);
    const total = operations().length;
    return {
      totalOperations: total,
      covered: covered.length,
      percent: total ? (100 * covered.length) / total : 100,
      uncovered: operations()
        .filter((o) => !this.#calls.has(o.key))
        .map((o) => o.key),
      calls: Object.fromEntries([...this.#calls].sort()),
      unmatched: Object.fromEntries([...this.#unmatched].sort()),
    };
  }

  /** ``reports/api-coverage-<worker>.json`` — merged by the reporter at the end of the run. */
  flush(dir: string = 'reports', worker: string = '0'): void {
    mkdirSync(dir, { recursive: true });
    writeFileSync(`${dir}/api-coverage-${worker}.json`, JSON.stringify(this.snapshot()));
  }
}

export const coverage = new ApiCoverage();

export function mergeCoverage(parts: CoverageReport[]): CoverageReport {
  const calls: Record<string, number> = {};
  const unmatched: Record<string, number> = {};
  for (const p of parts) {
    for (const [k, v] of Object.entries(p.calls)) calls[k] = (calls[k] ?? 0) + v;
    for (const [k, v] of Object.entries(p.unmatched)) unmatched[k] = (unmatched[k] ?? 0) + v;
  }
  const covered = operations()
    .filter((o) => calls[o.key])
    .map((o) => o.key);
  const total = operations().length;
  return {
    totalOperations: total,
    covered: covered.length,
    percent: total ? (100 * covered.length) / total : 100,
    uncovered: operations()
      .filter((o) => !calls[o.key])
      .map((o) => o.key),
    calls,
    unmatched,
  };
}

export function coverageMarkdown(r: CoverageReport): string {
  const lines = [
    `### API coverage by contract operation: ${r.covered}/${r.totalOperations} (${r.percent.toFixed(0)} %)`,
    '',
    '| Operation | operationId | Calls | Status |',
    '|-----------|-------------|------|--------|',
  ];
  for (const op of operations()) {
    const n = r.calls[op.key] ?? 0;
    lines.push(`| \`${op.key}\` | \`${op.operationId}\` | ${n} | ${n ? '✅' : '❌ not exercised'} |`);
  }
  const un = Object.entries(r.unmatched);
  if (un.length)
    lines.push(
      '',
      'Requests that matched no contract operation:',
      '',
      ...un.map(([k, v]) => `- \`${k}\` x${v}`),
    );
  return lines.join('\n') + '\n';
}

export { mediaType };
