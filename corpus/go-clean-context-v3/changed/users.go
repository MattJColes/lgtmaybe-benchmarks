// Package users looks up workspace users.
package users

import (
	"fmt"
	"strings"
)

// User is one row of the users table.
type User struct {
	ID   string
	Name string
}

// Querier runs a parameterised query and returns the matching users.
type Querier interface {
	Query(query string, args ...any) ([]User, error)
}

// Find returns the user with id; found is false when there is none.
func Find(db Querier, id string) (user User, found bool, err error) {
	users, err := db.Query("SELECT id, name FROM users WHERE id = ?", id)
	if err != nil || len(users) == 0 {
		return User{}, false, err
	}
	return users[0], true, nil
}

// MaxSearchResults caps how many users one search returns.
const MaxSearchResults = 50

// likeEscaper escapes LIKE wildcards and the escape character itself, in one pass.
var likeEscaper = strings.NewReplacer(`\`, `\\`, "%", `\%`, "_", `\_`)

// Search returns up to limit users whose name contains term, ordered by name.
// LIKE wildcards in term match literally.
func Search(db Querier, term string, limit int) ([]User, error) {
	if limit < 1 || limit > MaxSearchResults {
		return nil, fmt.Errorf("limit must be between 1 and %d", MaxSearchResults)
	}
	pattern := "%" + likeEscaper.Replace(term) + "%"
	return db.Query(
		`SELECT id, name FROM users WHERE name LIKE ? ESCAPE '\' ORDER BY name LIMIT ?`,
		pattern, limit,
	)
}
