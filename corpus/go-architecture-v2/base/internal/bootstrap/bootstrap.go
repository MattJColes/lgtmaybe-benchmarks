package bootstrap

import (
	"example.com/benchmark/internal/adapters/memory"
	"example.com/benchmark/internal/orders"
)

func Repository() orders.OrderRepository {
	return memory.New()
}
