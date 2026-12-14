package domain

import "example.com/benchmark/internal/adapters/postgres"

func CanWithdraw(store *postgres.Store, id string, amount int64) (bool, error) {
	balance, err := store.Balance(id)
	if err != nil {
		return false, err
	}
	return amount > 0 && balance >= amount, nil
}
