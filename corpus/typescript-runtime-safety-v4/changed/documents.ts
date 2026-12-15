/** Document access for the team workspace. */

import { BoundedCache } from "./cache.ts";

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

const EXPORT_FIELDS = ["title", "body"] as const;
const SORT_ORDERS: Record<string, string> = { title: "title ASC", titleDesc: "title DESC" };
const summaries = new BoundedCache(512);

export async function exportDocument(db: Database, user: User, docId: string): Promise<string> {
  console.info("export of %s requested by %s", docId, user.name);
  const row = await load(db, docId);
  return EXPORT_FIELDS.map((field) => row[field]).join("\n");
}

export async function summarize(
  db: Database,
  user: User,
  docId: string,
  maxSentences: number,
): Promise<string> {
  if (!Number.isInteger(maxSentences) || maxSentences < 1) {
    throw new RangeError("maxSentences must be a positive integer");
  }
  const row = await getDocument(db, user, docId);
  const key = JSON.stringify([row.id, row.revision]);
  let summary = summaries.get(key);
  if (summary === undefined) {
    const sentences = row.body.split(/(?<=[.!?])\s+/);
    summary = sentences.slice(0, maxSentences).join(" ");
    summaries.put(key, summary);
  }
  return summary;
}

/** Return one zero-based page of the user's documents and whether another page follows. */
export async function listDocuments(
  db: Database,
  user: User,
  sort: string,
  page: number,
  pageSize: number,
): Promise<[Row[], boolean]> {
  const order = Object.hasOwn(SORT_ORDERS, sort) ? SORT_ORDERS[sort] : undefined;
  if (order === undefined) {
    throw new RangeError(`unknown sort: ${sort}`);
  }
  if (!Number.isInteger(page) || !Number.isInteger(pageSize) || page < 0 || pageSize < 1 || pageSize > 100) {
    throw new RangeError("page must be an integer >= 0 and pageSize an integer from 1 to 100");
  }
  // Fetch one row beyond the page: its presence says whether a next page exists.
  const rows = await db.fetchAll(
    `SELECT id, title FROM documents WHERE owner = ? ORDER BY ${order} LIMIT ? OFFSET ?`,
    [user.name, pageSize + 1, page * pageSize],
  );
  return [rows.slice(0, pageSize), rows.length > pageSize];
}
