// Document access for the team workspace.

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
