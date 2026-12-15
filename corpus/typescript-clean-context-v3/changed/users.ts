import type { DatabaseSync } from "node:sqlite";

export interface UserRow {
  readonly id: string;
  readonly name: string;
}

/** Return one user by id, or undefined. */
export function findUser(db: DatabaseSync, userId: string): UserRow | undefined {
  return db.prepare("SELECT id, name FROM users WHERE id = ?").get(userId) as UserRow | undefined;
}

export const MAX_SEARCH_RESULTS = 50;

/** Escape LIKE wildcards so every character of `term` matches literally. */
function escapeLike(term: string): string {
  return term.replace(/[\\%_]/g, (char) => `\\${char}`);
}

/**
 * Return up to `limit` users whose name contains `term`.
 *
 * Matching is ASCII case-insensitive, as SQLite LIKE is; results are ordered by name.
 */
export function searchUsers(db: DatabaseSync, term: string, limit = 20): UserRow[] {
  if (!Number.isInteger(limit) || limit < 1 || limit > MAX_SEARCH_RESULTS) {
    throw new RangeError(`limit must be an integer from 1 to ${MAX_SEARCH_RESULTS}`);
  }
  const pattern = `%${escapeLike(term)}%`;
  return db
    .prepare("SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT ?")
    .all(pattern, limit) as unknown as UserRow[];
}
