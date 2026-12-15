// Document access for the team workspace.

abstract interface class Database {
  Map<String, String>? fetchOne(String sql, List<Object> params);

  List<Map<String, String>> fetchAll(String sql, List<Object> params);
}

/// Thrown for missing and forbidden documents alike, so callers cannot probe for IDs.
class DocumentAccessError implements Exception {
  final String documentId;

  const DocumentAccessError(this.documentId);
}

class User {
  final String name;

  const User(this.name);
}

Map<String, String> _load(Database db, String docId) {
  final row = db.fetchOne(
    'SELECT id, owner, title, body, revision FROM documents WHERE id = ?',
    [docId],
  );
  if (row == null) {
    throw DocumentAccessError(docId);
  }
  return row;
}

void _authorize(User user, Map<String, String> row) {
  if (row['owner'] != user.name) {
    throw DocumentAccessError(row['id']!);
  }
}

Map<String, String> getDocument(Database db, User user, String docId) {
  final row = _load(db, docId);
  _authorize(user, row);
  return row;
}
