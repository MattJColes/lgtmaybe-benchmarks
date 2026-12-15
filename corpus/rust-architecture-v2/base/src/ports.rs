use crate::model::Order;

#[derive(Debug, PartialEq, Eq)]
pub enum OrderError {
    NotFound(String),
    Storage(String),
}

pub trait OrderRepository {
    /// Stores `order`, replacing any stored order with the same `order_id`.
    fn save(&mut self, order: &Order) -> Result<(), OrderError>;

    /// Returns the stored order with `order_id`, or `None`.
    fn get(&self, order_id: &str) -> Result<Option<Order>, OrderError>;
}
