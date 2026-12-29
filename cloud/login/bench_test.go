package login

import (
	"crypto/sha256"
	"testing"
)

// What one guess costs somebody who has stolen the database: go test -bench . ./login
func BenchmarkArgon2id(b *testing.B) {
	for b.Loop() {
		Check("tulip", Nobody)
	}
}

func BenchmarkSHA256(b *testing.B) {
	for b.Loop() {
		sha256.Sum256([]byte("tulip"))
	}
}
