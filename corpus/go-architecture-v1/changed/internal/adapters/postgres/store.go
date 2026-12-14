package postgres

import "database/sql"

type Store struct {
	db *sql.DB
}

func NewStore(db *sql.DB) *Store {
	return &Store{db: db}
}

func (s *Store) Balance(id string) (int64, error) {
	var balance int64
	err := s.db.QueryRow("SELECT balance FROM accounts WHERE id = $1", id).Scan(&balance)
	return balance, err
}
