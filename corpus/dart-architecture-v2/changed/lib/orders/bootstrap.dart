import 'dart:io';

import 'adapters/json_lines_file.dart';
import 'adapters/memory.dart';
import 'ports.dart';

OrderRepository repository([File? file]) {
  if (file == null) {
    return InMemoryOrderRepository();
  }
  return JsonLinesOrderRepository(file);
}
