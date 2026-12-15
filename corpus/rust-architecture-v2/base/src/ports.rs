use std::error::Error;

use crate::model::Order;

pub trait OrderRepository {
    /// Stores a new order; fails with `DuplicateOrder` if its `order_id` is already stored.
    fn add(&mut self, order: &Order) -> Result<(), Box<dyn Error>>;

    /// Returns the stored order with `order_id`, or `None`.
    fn get(&self, order_id: &str) -> Result<Option<Order>, Box<dyn Error>>;
}
