package sqlite

import (
	"errors"
	"fmt"
)

// CopyTo writes a copy of the database into an empty file, without the bytes of deleted rows. Others may
// read and write in the meantime: the copy shows one moment.
func (s *Store) CopyTo(path string) error {
	_, err := s.db.Exec("VACUUM INTO ?", path)
	return err
}

// Deleted returns the random numbers of the notes that were deleted. They say nothing about the notes.
func (s *Store) Deleted() ([]string, error) {
	rows, err := s.db.Query("SELECT key FROM deleted ORDER BY key")
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var keys []string
	for rows.Next() {
		var key string
		if err := rows.Scan(&key); err != nil {
			return nil, err
		}
		keys = append(keys, key)
	}
	return keys, rows.Err()
}

// Forget prepares an old copy for being used: it checks the file, deletes the notes with these numbers, and
// ends all logins, because some of them were ended after the copy was made. It returns how many notes went.
func (s *Store) Forget(keys []string) (int, error) {
	defer s.wipe()
	var state string
	if err := s.db.QueryRow("PRAGMA integrity_check(1)").Scan(&state); err != nil || state != "ok" {
		return 0, errors.Join(fmt.Errorf("the copy is damaged: %s", state), err)
	}
	tx, err := s.db.Begin()
	if err != nil {
		return 0, err
	}
	defer tx.Rollback()
	gone := 0
	for _, key := range keys {
		result, err := tx.Exec("DELETE FROM documents WHERE key = ?", key)
		if err != nil {
			return 0, err
		}
		if number, _ := result.RowsAffected(); number > 0 {
			gone++
		}
		if _, err := tx.Exec("INSERT INTO deleted (key) VALUES (?) ON CONFLICT DO NOTHING", key); err != nil {
			return 0, err
		}
	}
	if _, err := tx.Exec("DELETE FROM tokens"); err != nil {
		return 0, err
	}
	return gone, tx.Commit()
}
