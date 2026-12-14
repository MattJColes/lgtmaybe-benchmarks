use crate::region::Region;

/// The API host serving a region.
pub fn endpoint(region: Region) -> &'static str {
    match region {
        Region::UsEast => "https://us-east.api.example.com",
        Region::UsWest => "https://us-west.api.example.com",
        Region::EuCentral => "https://eu-central.api.example.com",
        Region::ApSouth => "https://ap-south.api.example.com",
        Region::ApNorth => "https://ap-north.api.example.com",
    }
}
