import 'tier.dart';

/// Monthly list price per seat, in cents.
int monthlyPriceCents(Tier tier) => switch (tier) {
      Tier.free => 0,
      Tier.team => 1200,
      Tier.business => 2400,
      Tier.enterprise => 4800,
      Tier.startup => 600,
    };
