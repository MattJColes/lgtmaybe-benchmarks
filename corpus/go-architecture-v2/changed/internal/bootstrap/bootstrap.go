package bootstrap

import (
	"database/sql"

	"example.com/benchmark/internal/adapters/memory"
	"example.com/benchmark/internal/adapters/sqlstore"
	"example.com/benchmark/internal/orders"
)

// Repository uses SQLite when the caller passes a database it owns, memory otherwise.
func Repository(db *sql.DB) (orders.OrderRepository, error) {
	if db == nil {
		return memory.New(), nil
	}
	return sqlstore.New(db)
}
