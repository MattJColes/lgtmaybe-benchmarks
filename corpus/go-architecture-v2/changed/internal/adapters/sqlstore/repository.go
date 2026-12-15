// Package sqlstore keeps orders in SQLite so local runs survive a restart.
package sqlstore

import (
	"database/sql"
	"errors"
	"fmt"

	"example.com/benchmark/internal/orders"
)

type Repository struct {
	db *sql.DB
}

func New(db *sql.DB) (*Repository, error) {
	_, err := db.Exec("CREATE TABLE IF NOT EXISTS orders (" +
		"order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, status TEXT NOT NULL)")
	if err != nil {
		return nil, fmt.Errorf("create orders table: %w", err)
	}
	return &Repository{db: db}, nil
}

func (r *Repository) Add(order orders.Order) error {
	_, err := r.db.Exec(
		"INSERT INTO orders (order_id, customer_id, status) VALUES (?, ?, ?)",
		order.OrderID, order.CustomerID, order.Status,
	)
	if err != nil {
		return fmt.Errorf("insert order %s: %w", order.OrderID, err)
	}
	return nil
}

func (r *Repository) Get(orderID string) (orders.Order, bool, error) {
	var order orders.Order
	err := r.db.QueryRow(
		"SELECT order_id, customer_id, status FROM orders WHERE order_id = ?", orderID,
	).Scan(&order.OrderID, &order.CustomerID, &order.Status)
	// No row is the normal "not stored" answer, not a failure.
	if errors.Is(err, sql.ErrNoRows) {
		return orders.Order{}, false, nil
	}
	if err != nil {
		return orders.Order{}, false, fmt.Errorf("get order %s: %w", orderID, err)
	}
	return order, true, nil
}
