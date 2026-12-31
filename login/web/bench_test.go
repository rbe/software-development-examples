package web

import (
	"crypto/sha256"
	"testing"
)

// What one guess costs somebody who has stolen the database: go test -bench . ./web
func BenchmarkArgon2id(b *testing.B) {
	for b.Loop() {
		Check("tulip", nobody)
	}
}

func BenchmarkSHA256(b *testing.B) {
	for b.Loop() {
		sha256.Sum256([]byte("tulip"))
	}
}
