package app

import (
	"example.com/benchmark/internal/adapters/postgres"
	"example.com/benchmark/internal/domain"
)

func CheckWithdrawal(store *postgres.Store, id string, amount int64) (bool, error) {
	return domain.CanWithdraw(store, id, amount)
}
