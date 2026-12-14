import 'line_item.dart';

int orderTotal(Iterable<LineItem> items) =>
    items.fold<int>(0, (sum, item) => sum + item.unitCents * item.quantity);
