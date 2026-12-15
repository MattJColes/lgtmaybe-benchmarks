use std::error::Error;
use std::fmt;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Order {
    pub order_id: String,
    pub customer_id: String,
    pub status: String,
}

/// An order with this id is already stored.
#[derive(Debug, PartialEq, Eq)]
pub struct DuplicateOrder(pub String);

impl fmt::Display for DuplicateOrder {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "order {} already exists", self.0)
    }
}

impl Error for DuplicateOrder {}
