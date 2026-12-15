/**
 * Return `{ id, name }` for one user, or undefined.
 * @param {import("node:sqlite").DatabaseSync} database
 */
export function findUser(database, userId) {
  return database.prepare("SELECT id, name FROM users WHERE id = ?").get(userId);
}

export const MAX_SEARCH_RESULTS = 50;

/** Escape LIKE wildcards so every character of `term` matches literally. */
function escapeLike(term) {
  return term.replaceAll("\\", "\\\\").replaceAll("%", "\\%").replaceAll("_", "\\_");
}

/**
 * Return up to `limit` `{ id, name }` rows whose name contains `term`.
 * Matching is ASCII case-insensitive, as SQLite LIKE is; results are ordered by name.
 * @param {import("node:sqlite").DatabaseSync} database
 */
export function searchUsers(database, term, limit = 20) {
  if (!Number.isInteger(limit) || limit < 1 || limit > MAX_SEARCH_RESULTS) {
    throw new RangeError(`limit must be an integer from 1 to ${MAX_SEARCH_RESULTS}`);
  }
  const pattern = `%${escapeLike(term)}%`;
  return database
    .prepare("SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT ?")
    .all(pattern, limit);
}
