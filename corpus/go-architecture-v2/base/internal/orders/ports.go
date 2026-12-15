package orders

// OrderRepository is the port the order service stores orders through.
type OrderRepository interface {
	// Add stores a new order; it returns an error wrapping ErrDuplicateOrder if
	// an order with the same OrderID is already stored.
	Add(order Order) error
	// Get returns the stored order with orderID; found is false when there is none.
	Get(orderID string) (order Order, found bool, err error)
}
