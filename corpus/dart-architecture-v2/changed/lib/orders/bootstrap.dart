import 'dart:io';

import 'adapters/json_lines_file.dart';
import 'adapters/memory.dart';
import 'ports.dart';

/// Uses a JSON Lines file when the caller passes one, memory otherwise.
OrderRepository repository({File? file}) =>
    file == null ? InMemoryOrderRepository() : JsonLinesOrderRepository(file);
