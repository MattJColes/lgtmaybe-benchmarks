import type { DatabaseSync } from "node:sqlite";

export interface UserRow {
  readonly id: string;
  readonly name: string;
}

/** Return one user by id, or undefined. */
export function findUser(db: DatabaseSync, userId: string): UserRow | undefined {
  return db.prepare("SELECT id, name FROM users WHERE id = ?").get(userId) as UserRow | undefined;
}
