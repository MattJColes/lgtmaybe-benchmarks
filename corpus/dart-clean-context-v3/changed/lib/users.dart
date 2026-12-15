abstract interface class Database {
  List<Map<String, String>> query(String sql, List<Object> params);
}

/// Returns the user with [userId] as an id/name map, or null.
Map<String, String>? findUser(Database db, String userId) {
  final rows = db.query('SELECT id, name FROM users WHERE id = ?', [userId]);
  return rows.isEmpty ? null : rows.first;
}

const maxSearchResults = 50;

/// Escapes LIKE wildcards so every character of [term] matches literally.
String _escapeLike(String term) =>
    term.replaceAll(r'\', r'\\').replaceAll('%', r'\%').replaceAll('_', r'\_');

/// Returns up to [limit] users whose name contains [term], ordered by name.
///
/// Wildcards in [term] match literally; case sensitivity follows the database's LIKE.
List<Map<String, String>> searchUsers(Database db, String term, {int limit = 20}) {
  if (limit < 1 || limit > maxSearchResults) {
    throw RangeError.range(limit, 1, maxSearchResults, 'limit');
  }
  return db.query(
    r"SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\' ORDER BY name LIMIT ?",
    ['%${_escapeLike(term)}%', limit],
  );
}
