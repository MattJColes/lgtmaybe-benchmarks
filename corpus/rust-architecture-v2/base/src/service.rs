use crate::model::Order;
use crate::ports::{OrderError, OrderRepository};

pub fn place_order(
    repository: &mut dyn OrderRepository,
    order_id: &str,
    customer_id: &str,
) -> Result<Order, OrderError> {
    let order = Order {
        order_id: order_id.to_owned(),
        customer_id: customer_id.to_owned(),
        status: "pending".to_owned(),
    };
    repository.save(&order)?;
    Ok(order)
}

pub fn confirm_order(
    repository: &mut dyn OrderRepository,
    order_id: &str,
) -> Result<Order, OrderError> {
    let order = repository
        .get(order_id)?
        .ok_or_else(|| OrderError::NotFound(order_id.to_owned()))?;
    let confirmed = Order {
        status: "confirmed".to_owned(),
        ..order
    };
    repository.save(&confirmed)?;
    Ok(confirmed)
}
