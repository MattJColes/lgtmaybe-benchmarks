package postgres

import (
	"database/sql"
	"errors"
	"fmt"

	"example.com/benchmark/internal/domain"
)

type Store struct {
	db *sql.DB
}

func NewStore(db *sql.DB) *Store {
	return &Store{db: db}
}

func (s *Store) Load(id string) (domain.Account, error) {
	var balance int64
	err := s.db.QueryRow("SELECT balance FROM accounts WHERE id = $1", id).Scan(&balance)
	if errors.Is(err, sql.ErrNoRows) {
		return domain.Account{}, fmt.Errorf("account %q not found: %w", id, err)
	}
	if err != nil {
		return domain.Account{}, err
	}
	return domain.Account{ID: id, Balance: balance}, nil
}
