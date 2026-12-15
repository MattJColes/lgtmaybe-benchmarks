package orders

// OrderRepository is the port the order service stores orders through.
type OrderRepository interface {
	// Save stores order, replacing any stored order with the same OrderID.
	Save(order Order) error
	// Get returns the stored order with orderID; found is false when there is none.
	Get(orderID string) (order Order, found bool, err error)
}
