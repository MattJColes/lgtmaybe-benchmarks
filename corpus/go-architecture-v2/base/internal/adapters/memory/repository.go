package memory

import (
	"fmt"
	"sync"

	"example.com/benchmark/internal/orders"
)

type Repository struct {
	mu     sync.Mutex
	orders map[string]orders.Order
}

func New() *Repository {
	return &Repository{orders: map[string]orders.Order{}}
}

func (r *Repository) Add(order orders.Order) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, exists := r.orders[order.OrderID]; exists {
		return fmt.Errorf("%w: %s", orders.ErrDuplicateOrder, order.OrderID)
	}
	r.orders[order.OrderID] = order
	return nil
}

func (r *Repository) Get(orderID string) (orders.Order, bool, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	order, found := r.orders[orderID]
	return order, found, nil
}
