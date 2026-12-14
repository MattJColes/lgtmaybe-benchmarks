/// A deployment region.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Region {
    UsEast,
    UsWest,
    EuCentral,
    ApSouth,
    /// Launched without GPU capacity; batch jobs stay in the other regions.
    ApNorth,
}
