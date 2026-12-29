package sqlite

import (
	"database/sql"
	"errors"
	"fmt"
	"net/url"
	"path/filepath"
	"time"
)

// OpenReadOnly opens a database that aimeed has made. Every attempt to change it through this store
// is an error of SQLite itself, whatever the program around it does.
func OpenReadOnly(path string, clock func() time.Time) (*Store, error) {
	settings := url.Values{"mode": {"ro"}, "_pragma": {"query_only(1)", "busy_timeout(5000)"}}
	name := (&url.URL{Path: filepath.ToSlash(path)}).EscapedPath()
	db, err := sql.Open("sqlite", "file:"+name+"?"+settings.Encode())
	if err != nil {
		return nil, err
	}
	var version int
	if err := db.QueryRow("PRAGMA user_version").Scan(&version); err != nil {
		return nil, errors.Join(err, db.Close())
	}
	if version != len(migrations) {
		return nil, errors.Join(fmt.Errorf("%s has version %d and needs %d: start aimeed once", path, version, len(migrations)), db.Close())
	}
	return &Store{db, clock}, nil
}
