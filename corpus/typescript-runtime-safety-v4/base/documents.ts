/** Document access for the team workspace. */

export type Row = Record<string, string>;

export interface Database {
  fetchOne(sql: string, params: unknown[]): Promise<Row | undefined>;
  fetchAll(sql: string, params: unknown[]): Promise<Row[]>;
}

/** Thrown for missing and forbidden documents alike, so callers cannot probe for IDs. */
export class DocumentAccessError extends Error {}

export interface User {
  readonly name: string;
}

async function load(db: Database, docId: string): Promise<Row> {
  const row = await db.fetchOne(
    "SELECT id, owner, title, body, revision FROM documents WHERE id = ?",
    [docId],
  );
  if (row === undefined) {
    throw new DocumentAccessError(docId);
  }
  return row;
}

function authorize(user: User, row: Row): void {
  if (row.owner !== user.name) {
    throw new DocumentAccessError(row.id);
  }
}

export async function getDocument(db: Database, user: User, docId: string): Promise<Row> {
  const row = await load(db, docId);
  authorize(user, row);
  return row;
}
