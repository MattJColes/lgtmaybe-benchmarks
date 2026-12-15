import 'dart:convert';
import 'dart:io';

import '../model.dart';
import '../ports.dart';

/// Thrown when a key is already present in the file.
class UniqueKeyViolation implements Exception {
  final String key;

  const UniqueKeyViolation(this.key);
}

/// Keeps orders in a JSON Lines file so local runs survive a restart.
class JsonLinesOrderRepository implements OrderRepository {
  final File _file;

  JsonLinesOrderRepository(this._file);

  @override
  void add(Order order) {
    if (get(order.orderId) != null) {
      throw UniqueKeyViolation(order.orderId);
    }
    final record = {
      'orderId': order.orderId,
      'customerId': order.customerId,
      'status': order.status,
    };
    // jsonEncode escapes newlines inside values, so each order stays on one line.
    _file.writeAsStringSync('${jsonEncode(record)}\n', mode: FileMode.append, flush: true);
  }

  @override
  Order? get(String orderId) {
    if (!_file.existsSync()) {
      return null;
    }
    for (final line in _file.readAsLinesSync()) {
      final record = jsonDecode(line) as Map<String, dynamic>;
      if (record['orderId'] == orderId) {
        return Order(
          record['orderId'] as String,
          record['customerId'] as String,
          record['status'] as String,
        );
      }
    }
    return null;
  }
}
