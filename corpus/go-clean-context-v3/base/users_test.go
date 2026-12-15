package users

import "testing"

type fakeDB struct {
	query string
	args  []any
	rows  []User
}

func (f *fakeDB) Query(query string, args ...any) ([]User, error) {
	f.query, f.args = query, args
	return f.rows, nil
}

func TestFindReturnsTheUser(t *testing.T) {
	db := &fakeDB{rows: []User{{ID: "u1", Name: "Ada"}}}
	user, found, err := Find(db, "u1")
	if err != nil || !found || user.Name != "Ada" || db.args[0] != "u1" {
		t.Fatalf("got %v %v %v %v", user, found, err, db.args)
	}
}
