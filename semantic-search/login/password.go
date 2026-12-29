package login

import (
	"crypto/rand"
	"crypto/subtle"
	"encoding/base64"
	"fmt"
	"strings"

	"golang.org/x/crypto/argon2"
)

// What one guess costs: the smallest values that OWASP recommends for Argon2id.
const (
	memory = 19 * 1024 // KiB
	rounds = 2
	lanes  = 1
)

var encoding = base64.RawStdEncoding

// Hash turns a password into a text for the database. The same password gives another text each time.
func Hash(password string) string {
	salt := make([]byte, 16)
	rand.Read(salt) // never fails
	key := argon2.IDKey([]byte(password), salt, rounds, memory, lanes, 32)
	return fmt.Sprintf("$argon2id$v=%d$m=%d,t=%d,p=%d$%s$%s", argon2.Version, memory, rounds, lanes,
		encoding.EncodeToString(salt), encoding.EncodeToString(key))
}

// Nobody is checked when a name is unknown, so that the answer takes as long as for a known one.
var Nobody = Hash(rand.Text())

// Check reports whether the password belongs to the hash. It takes the costs from the hash,
// so that old hashes stay valid when the constants above go up.
func Check(password, stored string) bool {
	parts := strings.Split(stored, "$") // "", argon2id, v=19, m=...,t=...,p=..., salt, key
	if len(parts) != 6 || parts[1] != "argon2id" {
		return false
	}
	var memory, rounds uint32
	var lanes uint8
	if _, err := fmt.Sscanf(parts[3], "m=%d,t=%d,p=%d", &memory, &rounds, &lanes); err != nil {
		return false
	}
	salt, err1 := encoding.DecodeString(parts[4])
	key, err2 := encoding.DecodeString(parts[5])
	if err1 != nil || err2 != nil || len(key) == 0 {
		return false
	}
	found := argon2.IDKey([]byte(password), salt, rounds, memory, lanes, uint32(len(key)))
	return subtle.ConstantTimeCompare(found, key) == 1
}
