import 'adapters/memory.dart';
import 'ports.dart';

OrderRepository repository() => InMemoryOrderRepository();
