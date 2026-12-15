package orders

func PlaceOrder(repository OrderRepository, orderID, customerID string) (Order, error) {
	order := Order{OrderID: orderID, CustomerID: customerID, Status: "pending"}
	if err := repository.Add(order); err != nil {
		return Order{}, err
	}
	return order, nil
}
