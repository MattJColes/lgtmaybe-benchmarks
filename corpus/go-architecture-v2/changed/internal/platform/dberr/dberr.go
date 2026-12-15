// Package dberr classifies errors returned by the SQLite driver.
package dberr

import "errors"

// sqliteConstraintUnique is SQLite's extended result code SQLITE_CONSTRAINT_UNIQUE.
const sqliteConstraintUnique = 2067

// IsUniqueViolation reports whether err, or an error it wraps, is a SQLite
// UNIQUE or PRIMARY KEY constraint failure.
func IsUniqueViolation(err error) bool {
	var coded interface{ ExtendedCode() int }
	return errors.As(err, &coded) && coded.ExtendedCode() == sqliteConstraintUnique
}
