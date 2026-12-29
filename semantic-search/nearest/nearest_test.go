package nearest

import (
	"math"
	"math/rand/v2"
	"testing"
)

// invented returns a vector of the length 1 with this many numbers.
func invented(size int) []float32 {
	vector, sum := make([]float32, size), 0.0
	for i := range vector {
		number := rand.NormFloat64()
		vector[i], sum = float32(number), sum+number*number
	}
	for i := range vector {
		vector[i] /= float32(math.Sqrt(sum))
	}
	return vector
}

// With the tag "rust", this compares the library with the loop in Go. The sums are added up in
// another order, so the last digits may differ.
func TestScoresAreThoseOfTheLoop(t *testing.T) {
	for _, size := range []int{1, 2, 15, 16, 17, 768} {
		query, rows := invented(size), Bytes(nil)
		for range 50 {
			rows = append(rows, Bytes(invented(size))...)
		}
		rows = append(rows, Bytes(query)...)
		want := make([]float32, 51)
		plain(query, rows, want)
		got, err := Scores(query, rows)
		if err != nil || len(got) != 51 {
			t.Fatal(len(got), err)
		}
		for i := range want {
			if math.Abs(float64(got[i]-want[i])) > 1e-5 {
				t.Errorf("size %d, row %d: got %v, want %v", size, i, got[i], want[i])
			}
		}
		if math.Abs(float64(got[50])-1) > 1e-5 {
			t.Errorf("size %d: a vector and itself give %v", size, got[50])
		}
	}
}

func TestWrongLengths(t *testing.T) {
	for _, c := range []struct{ query, rows int }{{0, 4}, {2, 7}, {2, 12}} {
		if _, err := Scores(make([]float32, c.query), make([]byte, c.rows)); err == nil {
			t.Errorf("%d numbers against %d bytes: no error", c.query, c.rows)
		}
	}
	if got, err := Scores(make([]float32, 2), nil); len(got) != 0 || err != nil {
		t.Errorf("no rows: %v %v", got, err)
	}
}

func BenchmarkScores(b *testing.B) {
	query, rows := invented(768), Bytes(nil)
	for range 10_000 {
		rows = append(rows, Bytes(invented(768))...)
	}
	for b.Loop() {
		Scores(query, rows)
	}
}
