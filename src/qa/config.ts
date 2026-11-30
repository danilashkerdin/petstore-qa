import { randomInt } from 'node:crypto';

/** The service under test is bound to this exact image; every report refers to it. */
export const IMAGE_DIGEST = 'sha256:7013040e865d642be5ddafd113116710acdb16addb0c4c59d29f0a6d68d2aa93';
export const IMAGE = `swaggerapi/petstore3@${IMAGE_DIGEST}`;
export const GITHUB_REPO = 'danilashkerdin/petstore-qa';

export interface Settings {
  baseUrl: string;
  apiPrefix: string;
  /** milliseconds for every API call */
  timeoutMs: number;
  /** pinned run seed (``PETSTORE_RUN_SEED``) or null → random per process */
  runSeed: number | null;
  githubRepo: string;
}

export function loadSettings(env: NodeJS.ProcessEnv = process.env): Settings {
  return {
    baseUrl: env.PETSTORE_BASE_URL ?? 'http://localhost:8080',
    apiPrefix: '/api/v3',
    timeoutMs: Number(env.PETSTORE_TIMEOUT ?? 15_000),
    runSeed: env.PETSTORE_RUN_SEED ? Number(env.PETSTORE_RUN_SEED) : null,
    githubRepo: env.PETSTORE_GITHUB_REPO ?? GITHUB_REPO,
  };
}

export const settings = loadSettings();

let cachedSeed: number | undefined;
/** Run seed: pinned once per process so every worker/fixture of a run shares it. */
export function runSeed(): number {
  cachedSeed ??= settings.runSeed ?? randomInt(10_000_000, 100_000_000);
  return cachedSeed;
}

export const api_url = (): string => settings.baseUrl.replace(/\/$/, '') + settings.apiPrefix;
