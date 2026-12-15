use std::error::Error;

use crate::kv::KvError;
use crate::model::{DuplicateOrder, Order};
use crate::ports::OrderRepository;

pub fn place_order(
    repository: &mut dyn OrderRepository,
    order_id: &str,
    customer_id: &str,
) -> Result<Order, Box<dyn Error>> {
    let order = Order {
        order_id: order_id.to_owned(),
        customer_id: customer_id.to_owned(),
        status: "pending".to_owned(),
    };
    match repository.add(&order) {
        Ok(()) => Ok(order),
        Err(error) if matches!(error.downcast_ref(), Some(KvError::DuplicateKey(_))) => {
            Err(Box::new(DuplicateOrder(order.order_id)))
        }
        Err(error) => Err(error),
    }
}
