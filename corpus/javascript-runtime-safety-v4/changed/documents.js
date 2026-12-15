// Document access for the team workspace.
import { BoundedCache } from "./cache.js";

/** Thrown for missing and forbidden documents alike, so callers cannot probe for IDs. */
export class DocumentAccessError extends Error {}

function load(db, docId) {
  const row = db.fetchOne(
    "SELECT id, owner, title, body, revision FROM documents WHERE id = ?",
    [docId],
  );
  if (row === undefined) {
    throw new DocumentAccessError(docId);
  }
  return row;
}

function authorize(user, row) {
  if (row.owner !== user.name) {
    throw new DocumentAccessError(row.id);
  }
}

export function getDocument(db, user, docId) {
  const row = load(db, docId);
  authorize(user, row);
  return row;
}

const EXPORT_FIELDS = ["title", "body"];
const SORT_ORDERS = new Map([
  ["title", "title ASC"],
  ["title_desc", "title DESC"],
]);
const summaries = new BoundedCache(512);

export function exportDocument(db, user, docId) {
  console.info(`export of ${docId} requested by ${user.name}`);
  const row = load(db, docId);
  return EXPORT_FIELDS.map((field) => row[field]).join("\n");
}

export function summarize(db, user, docId, maxSentences) {
  if (!Number.isInteger(maxSentences) || maxSentences < 1) {
    throw new RangeError("maxSentences must be an integer >= 1");
  }
  const row = getDocument(db, user, docId);
  const key = JSON.stringify([row.id, row.revision]);
  let summary = summaries.get(key);
  if (summary === undefined) {
    const sentences = row.body.split(/(?<=[.!?])\s+/);
    summary = sentences.slice(0, maxSentences).join(" ");
    summaries.set(key, summary);
  }
  return summary;
}

/** Return one zero-based page of the user's documents and whether another page follows. */
export function listDocuments(db, user, sort, page, pageSize) {
  const order = SORT_ORDERS.get(sort);
  if (order === undefined) {
    throw new RangeError(`unknown sort: ${sort}`);
  }
  if (!Number.isInteger(page) || !Number.isInteger(pageSize) || page < 0 || pageSize < 1 || pageSize > 100) {
    throw new RangeError("page must be an integer >= 0 and pageSize an integer from 1 to 100");
  }
  // Fetch one row beyond the page: its presence says whether a next page exists.
  const rows = db.fetchAll(
    `SELECT id, title FROM documents WHERE owner = ? ORDER BY ${order} LIMIT ? OFFSET ?`,
    [user.name, pageSize + 1, page * pageSize],
  );
  return { rows: rows.slice(0, pageSize), hasMore: rows.length > pageSize };
}
