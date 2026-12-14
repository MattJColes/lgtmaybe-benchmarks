use std::str::FromStr;

use crate::region::Region;

/// Parses the `region` value from the service config file.
impl FromStr for Region {
    type Err = String;

    fn from_str(value: &str) -> Result<Self, Self::Err> {
        match value {
            "us-east" => Ok(Region::UsEast),
            "us-west" => Ok(Region::UsWest),
            "eu-central" => Ok(Region::EuCentral),
            "ap-south" => Ok(Region::ApSouth),
            _ => Err(format!("unknown region {value}")),
        }
    }
}
