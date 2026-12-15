package bootstrap

import (
	"example.com/benchmark/internal/adapters/csvfile"
	"example.com/benchmark/internal/adapters/memory"
	"example.com/benchmark/internal/orders"
)

// Repository stores orders in memory, or in the CSV file at path when one is given.
func Repository(path string) orders.OrderRepository {
	if path == "" {
		return memory.New()
	}
	return csvfile.New(path)
}
