use std::collections::HashMap;
use std::error::Error;

use crate::model::{DuplicateOrder, Order};
use crate::ports::OrderRepository;

#[derive(Default)]
pub struct InMemoryOrderRepository {
    orders: HashMap<String, Order>,
}

impl OrderRepository for InMemoryOrderRepository {
    fn add(&mut self, order: &Order) -> Result<(), Box<dyn Error>> {
        if self.orders.contains_key(&order.order_id) {
            return Err(Box::new(DuplicateOrder(order.order_id.clone())));
        }
        self.orders.insert(order.order_id.clone(), order.clone());
        Ok(())
    }

    fn get(&self, order_id: &str) -> Result<Option<Order>, Box<dyn Error>> {
        Ok(self.orders.get(order_id).cloned())
    }
}
