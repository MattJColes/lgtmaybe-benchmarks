use crate::region::Region;

/// Regions with GPU capacity for batch jobs.
pub const GPU_REGIONS: [Region; 3] = [Region::UsEast, Region::UsWest, Region::EuCentral];

pub fn has_gpus(region: Region) -> bool {
    GPU_REGIONS.contains(&region)
}
