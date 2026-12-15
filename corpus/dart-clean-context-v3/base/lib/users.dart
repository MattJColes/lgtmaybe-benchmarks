abstract interface class Database {
  List<Map<String, String>> query(String sql, List<Object> params);
}

/// Returns the user with [userId] as an id/name map, or null.
Map<String, String>? findUser(Database db, String userId) {
  final rows = db.query('SELECT id, name FROM users WHERE id = ?', [userId]);
  return rows.isEmpty ? null : rows.first;
}
