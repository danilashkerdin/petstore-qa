import { readFileSync } from 'node:fs';

/** Value of a CLI option given as ``--name value``; ``undefined`` when absent. */
export function arg(name: string): string | undefined {
  const i = process.argv.indexOf(name);
  return i < 0 ? undefined : process.argv[i + 1];
}

/** Read and parse a JSON file. */
export function readJson<T>(path: string): T {
  return JSON.parse(readFileSync(path, 'utf8')) as T;
}
