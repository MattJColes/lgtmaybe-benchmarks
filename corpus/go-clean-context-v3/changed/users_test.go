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

func TestSearchEscapesWildcards(t *testing.T) {
	db := &fakeDB{}
	if _, err := Search(db, `100%_a\`, 10); err != nil {
		t.Fatal(err)
	}
	if want := `%100\%\_a\\%`; db.args[0] != want || db.args[1] != 10 {
		t.Fatalf("got %v, want pattern %s", db.args, want)
	}
}

func TestSearchRejectsAnOutOfRangeLimit(t *testing.T) {
	for _, limit := range []int{0, MaxSearchResults + 1} {
		if _, err := Search(&fakeDB{}, "a", limit); err == nil {
			t.Fatalf("limit %d accepted", limit)
		}
	}
}
