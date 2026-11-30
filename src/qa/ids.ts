import { runSeed } from './config.js';

const SPACE = 10_000;

/** Run-unique int64 ids / usernames (ADR-003): ``seed * 10_000 + n`` never collides between runs. */
export class RunIds {
  readonly seed: number;
  #n = 0;

  constructor(seed: number = runSeed()) {
    if (!Number.isInteger(seed) || seed < 10_000_000 || seed > 99_999_999) {
      throw new Error(`RunIds seed must be an 8-digit integer, got ${seed}`);
    }
    this.seed = seed;
  }

  next(): number {
    return this.seed * SPACE + this.#n++;
  }
  username(prefix = 'u'): string {
    return `qa_${prefix}_${this.seed}_${this.#n++}`;
  }
  tag(): string {
    return `qa-tag-${this.seed}-${this.#n++}`;
  }
  name(prefix: string): string {
    return `${prefix}-${this.seed}-${this.#n++}`;
  }
}
