package documents

import (
	"errors"
	"testing"
)

var rows = map[string]map[string]string{
	"doc-1": {"id": "doc-1", "owner": "alice", "title": "Plan", "body": "One. Two.", "revision": "3"},
}

type fakeDB struct{}

func (fakeDB) FetchOne(query string, args ...any) (map[string]string, error) {
	return rows[args[0].(string)], nil
}

func (fakeDB) FetchAll(query string, args ...any) ([]map[string]string, error) {
	return nil, nil
}

func TestOwnerReadsDocument(t *testing.T) {
	row, err := GetDocument(fakeDB{}, User{Name: "alice"}, "doc-1")
	if err != nil || row["title"] != "Plan" {
		t.Fatalf("got %v, %v", row, err)
	}
}

func TestOtherUserCannotReadDocument(t *testing.T) {
	if _, err := GetDocument(fakeDB{}, User{Name: "mallory"}, "doc-1"); !errors.Is(err, ErrAccess) {
		t.Fatalf("got %v", err)
	}
}

func TestOtherUserCannotExportDocument(t *testing.T) {
	if _, err := ExportDocument(fakeDB{}, User{Name: "mallory"}, "doc-2"); !errors.Is(err, ErrAccess) {
		t.Fatalf("got %v", err)
	}
}
