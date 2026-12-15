package orders

import (
	"fmt"

	"example.com/benchmark/internal/platform/dberr"
)

func PlaceOrder(repository OrderRepository, orderID, customerID string) (Order, error) {
	order := Order{OrderID: orderID, CustomerID: customerID, Status: "pending"}
	if err := repository.Add(order); err != nil {
		if dberr.IsUniqueViolation(err) {
			return Order{}, fmt.Errorf("%w: %s", ErrDuplicateOrder, orderID)
		}
		return Order{}, err
	}
	return order, nil
}
