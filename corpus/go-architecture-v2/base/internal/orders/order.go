package orders

import "errors"

type Order struct {
	OrderID    string
	CustomerID string
	Status     string
}

// ErrDuplicateOrder means an order with this OrderID is already stored.
var ErrDuplicateOrder = errors.New("duplicate order")
