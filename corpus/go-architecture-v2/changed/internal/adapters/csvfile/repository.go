package csvfile

import (
	"encoding/csv"
	"errors"
	"io"
	"io/fs"
	"os"

	"example.com/benchmark/internal/orders"
)

// Repository keeps orders in a CSV file so local runs survive a restart.
type Repository struct {
	path string
}

func New(path string) *Repository {
	return &Repository{path: path}
}

func (r *Repository) Save(order orders.Order) (err error) {
	file, err := os.OpenFile(r.path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	defer func() {
		if closeErr := file.Close(); err == nil {
			err = closeErr
		}
	}()
	writer := csv.NewWriter(file)
	if err := writer.Write([]string{order.OrderID, order.CustomerID, order.Status}); err != nil {
		return err
	}
	// Write only buffers the record: Flush sends it to the file and Error reports any failure.
	writer.Flush()
	return writer.Error()
}

func (r *Repository) Get(orderID string) (orders.Order, bool, error) {
	file, err := os.Open(r.path)
	if errors.Is(err, fs.ErrNotExist) {
		return orders.Order{}, false, nil
	}
	if err != nil {
		return orders.Order{}, false, err
	}
	defer file.Close()
	reader := csv.NewReader(file)
	reader.FieldsPerRecord = 3
	for {
		record, err := reader.Read()
		if errors.Is(err, io.EOF) {
			return orders.Order{}, false, nil
		}
		if err != nil {
			return orders.Order{}, false, err
		}
		if record[0] == orderID {
			return orders.Order{OrderID: record[0], CustomerID: record[1], Status: record[2]}, true, nil
		}
	}
}
