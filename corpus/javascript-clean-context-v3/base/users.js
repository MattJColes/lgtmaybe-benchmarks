/**
 * Return `{ id, name }` for one user, or undefined.
 * @param {import("node:sqlite").DatabaseSync} database
 */
export function findUser(database, userId) {
  return database.prepare("SELECT id, name FROM users WHERE id = ?").get(userId);
}
