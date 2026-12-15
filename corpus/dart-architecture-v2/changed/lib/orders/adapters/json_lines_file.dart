import 'dart:convert';
import 'dart:io';

import '../model.dart';
import '../ports.dart';

/// Keeps orders in a JSON Lines file so local runs survive a restart.
class JsonLinesOrderRepository implements OrderRepository {
  final File _file;

  JsonLinesOrderRepository(this._file);

  @override
  void save(Order order) {
    // jsonEncode escapes newlines inside values, so each order stays on one line.
    final line = jsonEncode([order.orderId, order.customerId, order.status]);
    _file.writeAsStringSync('$line\n', mode: FileMode.append, flush: true);
  }

  @override
  Order? get(String orderId) {
    if (!_file.existsSync()) {
      return null;
    }
    for (final line in _file.readAsLinesSync()) {
      final row = (jsonDecode(line) as List).cast<String>();
      if (row[0] == orderId) {
        return Order(row[0], row[1], row[2]);
      }
    }
    return null;
  }
}
