// Document access for the team workspace.

import 'dart:developer' as developer;

import 'cache.dart';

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

const exportFields = ['title', 'body'];
const sortOrders = {'title': 'title ASC', 'title_desc': 'title DESC'};
final _summaries = BoundedCache(512);

String exportDocument(Database db, User user, String docId) {
  developer.log('export of $docId requested by ${user.name}', name: 'documents');
  final row = _load(db, docId);
  return exportFields.map((field) => row[field]!).join('\n');
}

String summarize(Database db, User user, String docId, int maxSentences) {
  if (maxSentences < 1) {
    throw ArgumentError.value(maxSentences, 'maxSentences', 'must be >= 1');
  }
  final row = getDocument(db, user, docId);
  final key = (row['id'], row['revision']);
  var summary = _summaries.get(key);
  if (summary == null) {
    final sentences = row['body']!.split(RegExp(r'(?<=[.!?])\s+'));
    summary = sentences.take(maxSentences).join(' ');
    _summaries.put(key, summary);
  }
  return summary;
}

/// Returns one zero-based page of the user's documents and whether another page follows.
(List<Map<String, String>>, bool) listDocuments(
  Database db,
  User user,
  String sort,
  int page,
  int pageSize,
) {
  final order = sortOrders[sort];
  if (order == null) {
    throw ArgumentError.value(sort, 'sort', 'unknown sort');
  }
  if (page < 0 || pageSize < 1 || pageSize > 100) {
    throw ArgumentError('page must be >= 0 and pageSize between 1 and 100');
  }
  // Fetch one row beyond the page: its presence says whether a next page exists.
  final rows = db.fetchAll(
    'SELECT id, title FROM documents WHERE owner = ? ORDER BY $order LIMIT ? OFFSET ?',
    [user.name, pageSize + 1, page * pageSize],
  );
  return (rows.take(pageSize).toList(), rows.length > pageSize);
}
