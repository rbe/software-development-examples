package store

import (
	"crypto/rand"
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"errors"
	"fmt"
	"io/fs"
	"time"
)

// User is somebody who may log in. Password is a hash, never the password itself.
type User struct {
	ID       int64
	Name     string
	Password string
}

// The kinds of tokens. A session is a login, a device is a browser that has logged in before.
const (
	Session = "session"
	Device  = "device"
)

// SetUser makes a user, or gives an old one a new password and ends all logins under the old one.
func (s *Store) SetUser(name, hash string) error {
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if _, err := tx.Exec(`INSERT INTO users (name, password) VALUES (?, ?)
		ON CONFLICT (name) DO UPDATE SET password = excluded.password`, name, hash); err != nil {
		return err
	}
	if _, err := tx.Exec("DELETE FROM tokens WHERE user_id = (SELECT id FROM users WHERE name = ?)", name); err != nil {
		return err
	}
	return tx.Commit()
}

// User returns the user with this name. The error is fs.ErrNotExist if there is none.
func (s *Store) User(name string) (User, error) {
	return s.user("name = ?", name)
}

// UserByToken returns the user to whom a token was given, as long as it is valid.
func (s *Store) UserByToken(kind, token string) (User, error) {
	return s.user("id = (SELECT user_id FROM tokens WHERE hash = ? AND kind = ? AND expires > ?)",
		fingerprint(token), kind, time.Now().Unix())
}

// UserByIdentity returns the user who is connected with an account at another service.
func (s *Store) UserByIdentity(issuer, subject string) (User, error) {
	return s.user("id = (SELECT user_id FROM identities WHERE issuer = ? AND subject = ?)", issuer, subject)
}

func (s *Store) user(condition string, values ...any) (User, error) {
	var user User
	err := s.db.QueryRow("SELECT id, name, password FROM users WHERE "+condition, values...).
		Scan(&user.ID, &user.Name, &user.Password)
	if errors.Is(err, sql.ErrNoRows) {
		return User{}, fmt.Errorf("user: %w", fs.ErrNotExist)
	}
	return user, err
}

// Connect remembers that an account at another service belongs to a user.
// The error is fs.ErrExist if it already belongs to somebody else.
func (s *Store) Connect(user User, issuer, subject string) error {
	_, err := s.db.Exec("INSERT INTO identities (issuer, subject, user_id) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
		issuer, subject, user.ID)
	if err != nil {
		return err
	}
	if owner, err := s.UserByIdentity(issuer, subject); err != nil || owner.ID != user.ID {
		return errors.Join(err, fs.ErrExist)
	}
	return nil
}

// NewToken makes a random token for a user. The database keeps only its hash.
func (s *Store) NewToken(kind string, user User, lasts time.Duration) (string, error) {
	now := time.Now()
	if _, err := s.db.Exec("DELETE FROM tokens WHERE expires <= ?", now.Unix()); err != nil {
		return "", err
	}
	token := rand.Text()
	_, err := s.db.Exec("INSERT INTO tokens (hash, kind, user_id, expires) VALUES (?, ?, ?, ?)",
		fingerprint(token), kind, user.ID, now.Add(lasts).Unix())
	return token, err
}

// DropToken makes a token worthless.
func (s *Store) DropToken(token string) error {
	_, err := s.db.Exec("DELETE FROM tokens WHERE hash = ?", fingerprint(token))
	return err
}

// fingerprint may be fast, because nobody can guess a random token of 128 bits.
func fingerprint(token string) string {
	sum := sha256.Sum256([]byte(token))
	return hex.EncodeToString(sum[:])
}
