use std::collections::HashMap;

use crate::model::Order;
use crate::ports::{OrderError, OrderRepository};

#[derive(Default)]
pub struct InMemoryOrderRepository {
    orders: HashMap<String, Order>,
}

impl OrderRepository for InMemoryOrderRepository {
    fn save(&mut self, order: &Order) -> Result<(), OrderError> {
        self.orders.insert(order.order_id.clone(), order.clone());
        Ok(())
    }

    fn get(&self, order_id: &str) -> Result<Option<Order>, OrderError> {
        Ok(self.orders.get(order_id).cloned())
    }
}
