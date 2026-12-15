use std::error::Error;

use crate::kv::Table;
use crate::model::Order;
use crate::ports::OrderRepository;

/// Keeps orders in the embedded key-value table, keyed by order id.
pub struct KvOrderRepository {
    table: Table<(String, String)>,
}

impl KvOrderRepository {
    pub fn new(table: Table<(String, String)>) -> Self {
        Self { table }
    }
}

impl OrderRepository for KvOrderRepository {
    fn add(&mut self, order: &Order) -> Result<(), Box<dyn Error>> {
        let row = (order.customer_id.clone(), order.status.clone());
        self.table.insert_unique(&order.order_id, row)?;
        Ok(())
    }

    fn get(&self, order_id: &str) -> Result<Option<Order>, Box<dyn Error>> {
        Ok(self.table.get(order_id).map(|(customer_id, status)| Order {
            order_id: order_id.to_owned(),
            customer_id: customer_id.clone(),
            status: status.clone(),
        }))
    }
}
