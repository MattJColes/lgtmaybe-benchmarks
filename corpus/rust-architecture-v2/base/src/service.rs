use std::error::Error;

use crate::model::Order;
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
    repository.add(&order)?;
    Ok(order)
}
