import '../lib/documents.dart';

const rows = {
  'doc-1': {
    'id': 'doc-1',
    'owner': 'alice',
    'title': 'Plan',
    'body': 'One. Two.',
    'revision': '3',
  },
};

class FakeDb implements Database {
  @override
  Map<String, String>? fetchOne(String sql, List<Object> params) => rows[params[0]];

  @override
  List<Map<String, String>> fetchAll(String sql, List<Object> params) => [];
}

void expectAccessError(void Function() action) {
  try {
    action();
  } on DocumentAccessError {
    return;
  }
  throw StateError('expected DocumentAccessError');
}

void main() {
  if (getDocument(FakeDb(), const User('alice'), 'doc-1')['title'] != 'Plan') {
    throw StateError('owner cannot read document');
  }
  expectAccessError(() => getDocument(FakeDb(), const User('mallory'), 'doc-1'));
  expectAccessError(() => exportDocument(FakeDb(), const User('mallory'), 'doc-2'));
}
