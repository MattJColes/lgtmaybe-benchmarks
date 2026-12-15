import '../lib/users.dart';

class RecordingDb implements Database {
  final List<Map<String, String>> rows;
  String? sql;
  List<Object>? params;

  RecordingDb([this.rows = const []]);

  @override
  List<Map<String, String>> query(String sql, List<Object> params) {
    this.sql = sql;
    this.params = params;
    return rows;
  }
}

void check(bool condition, String message) {
  if (!condition) throw StateError(message);
}

void main() {
  final db = RecordingDb([
    {'id': 'u1', 'name': 'Ada'},
  ]);
  check(findUser(db, 'u1')?['name'] == 'Ada', 'findUser returns the row');
  check(db.params!.single == 'u1', 'findUser binds the id');
}
