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

  final search = RecordingDb();
  searchUsers(search, r'50%_off\');
  check(search.params![0] == r'%50\%\_off\\%', 'wildcards and the escape character are escaped');
  check(search.params![1] == 20, 'default limit is bound');
  check(search.sql!.contains(r"ESCAPE '\'"), 'the query names the escape character');
  var rejected = false;
  try {
    searchUsers(search, 'a', limit: 51);
  } on RangeError {
    rejected = true;
  }
  check(rejected, 'a limit above the maximum is rejected');
}
