package query

import (
	"os"
	"testing"
)

// go test -bench Split ./query measures how long Split takes for one report.
func BenchmarkSplit(b *testing.B) {
	data, err := os.ReadFile("../big/2015-01-01-report.txt")
	if err != nil {
		b.Skip("make the folder big first: python3 big.py big 2000")
	}
	text := string(data)
	for b.Loop() {
		Split(text)
	}
}
