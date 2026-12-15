package orders

import "fmt"

func PlaceOrder(repository OrderRepository, orderID, customerID string) (Order, error) {
	order := Order{OrderID: orderID, CustomerID: customerID, Status: "pending"}
	if err := repository.Save(order); err != nil {
		return Order{}, err
	}
	return order, nil
}

func ConfirmOrder(repository OrderRepository, orderID string) (Order, error) {
	order, found, err := repository.Get(orderID)
	if err != nil {
		return Order{}, err
	}
	if !found {
		return Order{}, fmt.Errorf("order %s not found", orderID)
	}
	order.Status = "confirmed"
	if err := repository.Save(order); err != nil {
		return Order{}, err
	}
	return order, nil
}
