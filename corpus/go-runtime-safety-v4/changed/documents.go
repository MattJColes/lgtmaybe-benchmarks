// Package documents provides document access for the team workspace.
package documents

import (
	"errors"
	"fmt"
	"log"
	"regexp"
	"strings"
)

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

var (
	exportFields  = []string{"title", "body"}
	sortOrders    = map[string]string{"title": "title ASC", "title_desc": "title DESC"}
	sentenceBreak = regexp.MustCompile(`[.!?]\s+`)
	summaries     = NewBoundedCache(512)
)

func ExportDocument(db Database, user User, docID string) (string, error) {
	log.Printf("export of %q requested by %q", docID, user.Name)
	row, err := load(db, docID)
	if err != nil {
		return "", err
	}
	parts := make([]string, 0, len(exportFields))
	for _, field := range exportFields {
		parts = append(parts, row[field])
	}
	return strings.Join(parts, "\n"), nil
}

func splitSentences(body string) []string {
	var sentences []string
	start := 0
	for _, match := range sentenceBreak.FindAllStringIndex(body, -1) {
		sentences = append(sentences, body[start:match[0]+1])
		start = match[1]
	}
	return append(sentences, body[start:])
}

func Summarize(db Database, user User, docID string, maxSentences int) (string, error) {
	if maxSentences < 1 {
		return "", errors.New("maxSentences must be >= 1")
	}
	row, err := GetDocument(db, user, docID)
	if err != nil {
		return "", err
	}
	key := Key{row["id"], row["revision"]}
	summary, ok := summaries.Get(key)
	if !ok {
		sentences := splitSentences(row["body"])
		summary = strings.Join(sentences[:min(maxSentences, len(sentences))], " ")
		summaries.Put(key, summary)
	}
	return summary, nil
}

// ListDocuments returns one zero-based page of the user's documents and whether another page follows.
func ListDocuments(db Database, user User, sort string, page, pageSize int) ([]map[string]string, bool, error) {
	order, ok := sortOrders[sort]
	if !ok {
		return nil, false, fmt.Errorf("unknown sort: %q", sort)
	}
	if page < 0 || pageSize < 1 || pageSize > 100 {
		return nil, false, errors.New("page must be >= 0 and pageSize between 1 and 100")
	}
	// Fetch one row beyond the page: its presence says whether a next page exists.
	rows, err := db.FetchAll(
		fmt.Sprintf("SELECT id, title FROM documents WHERE owner = ? ORDER BY %s LIMIT ? OFFSET ?", order),
		user.Name, pageSize+1, page*pageSize,
	)
	if err != nil {
		return nil, false, err
	}
	if len(rows) > pageSize {
		return rows[:pageSize], true, nil
	}
	return rows, false, nil
}
