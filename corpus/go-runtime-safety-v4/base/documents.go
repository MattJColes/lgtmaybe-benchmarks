// Package documents provides document access for the team workspace.
package documents

import "errors"

// Database runs parameterised queries; a missing row is returned as nil.
type Database interface {
	FetchOne(query string, args ...any) (map[string]string, error)
	FetchAll(query string, args ...any) ([]map[string]string, error)
}

// ErrAccess is returned for missing and forbidden documents alike, so callers cannot probe for IDs.
var ErrAccess = errors.New("document not accessible")

type User struct {
	Name string
}

func load(db Database, docID string) (map[string]string, error) {
	row, err := db.FetchOne("SELECT id, owner, title, body, revision FROM documents WHERE id = ?", docID)
	if err != nil {
		return nil, err
	}
	if row == nil {
		return nil, ErrAccess
	}
	return row, nil
}

func authorize(user User, row map[string]string) error {
	if row["owner"] != user.Name {
		return ErrAccess
	}
	return nil
}

func GetDocument(db Database, user User, docID string) (map[string]string, error) {
	row, err := load(db, docID)
	if err != nil {
		return nil, err
	}
	if err := authorize(user, row); err != nil {
		return nil, err
	}
	return row, nil
}
