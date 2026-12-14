import 'tier.dart';

/// The tier names shown in the plan picker.
List<String> planNames() => [for (final tier in Tier.values) tier.name];
