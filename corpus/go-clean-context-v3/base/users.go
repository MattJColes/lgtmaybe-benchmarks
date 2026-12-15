// Package users looks up workspace users.
package users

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
