package sqlite

import (
	"crypto/rand"
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"errors"
	"fmt"
	"io/fs"
	"time"

	"example.org/aimee/login"
)

// SetUser makes a user, or gives an old one a new password and ends all logins under the old one.
func (s *Store) SetUser(name, password string) error {
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if _, err := tx.Exec(`INSERT INTO users (name, password) VALUES (?, ?)
		ON CONFLICT (name) DO UPDATE SET password = excluded.password`, name, login.Hash(password)); err != nil {
		return err
	}
	if _, err := tx.Exec("DELETE FROM tokens WHERE user_id = (SELECT id FROM users WHERE name = ?)", name); err != nil {
		return err
	}
	return tx.Commit()
}

// Users returns all users, the oldest first.
func (s *Store) Users() ([]login.User, error) {
	rows, err := s.db.Query("SELECT id, name FROM users ORDER BY id")
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var users []login.User
	for rows.Next() {
		var user login.User
		if err := rows.Scan(&user.ID, &user.Name); err != nil {
			return nil, err
		}
		users = append(users, user)
	}
	return users, rows.Err()
}

// UserByPassword returns the user with this name and this password. The error is fs.ErrNotExist
// if there is none, and it does not say which of the two is wrong. The hash stays here.
func (s *Store) UserByPassword(name, password string) (login.User, error) {
	hash := login.Nobody
	err := s.db.QueryRow("SELECT password FROM users WHERE name = ?", name).Scan(&hash)
	if err != nil && !errors.Is(err, sql.ErrNoRows) {
		return login.User{}, err
	}
	if !login.Check(password, hash) {
		return login.User{}, fmt.Errorf("user: %w", fs.ErrNotExist)
	}
	return s.user("name = ?", name)
}

// UserByToken returns the user to whom a token was given, as long as it is valid.
func (s *Store) UserByToken(kind, token string) (login.User, error) {
	return s.user("id = (SELECT user_id FROM tokens WHERE hash = ? AND kind = ? AND expires > ?)",
		fingerprint(token), kind, s.clock().Unix())
}

// UserByIdentity returns the user who is connected with an account at another service.
func (s *Store) UserByIdentity(issuer, subject string) (login.User, error) {
	return s.user("id = (SELECT user_id FROM identities WHERE issuer = ? AND subject = ?)", issuer, subject)
}

func (s *Store) user(condition string, values ...any) (login.User, error) {
	var user login.User
	err := s.db.QueryRow("SELECT id, name FROM users WHERE "+condition, values...).Scan(&user.ID, &user.Name)
	if errors.Is(err, sql.ErrNoRows) {
		return login.User{}, fmt.Errorf("user: %w", fs.ErrNotExist)
	}
	return user, err
}

// Connect remembers that an account at another service belongs to a user.
// The error is fs.ErrExist if it already belongs to somebody else.
func (s *Store) Connect(user login.User, issuer, subject string) error {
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
func (s *Store) NewToken(kind string, user login.User, lasts time.Duration) (string, error) {
	now := s.clock()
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
