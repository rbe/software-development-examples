// Package nearest compares a vector with many others. With the build tag "rust", the library in src does
// the work, and without it plain.go does, more slowly.
package nearest

import (
	"encoding/binary"
	"fmt"
	"math"
)

// Bytes returns a vector in the form in which it is stored: four bytes for each number.
func Bytes(vector []float32) []byte {
	stored := make([]byte, 0, 4*len(vector))
	for _, number := range vector {
		stored = binary.LittleEndian.AppendUint32(stored, math.Float32bits(number))
	}
	return stored
}

// Vector turns the result of Bytes back into numbers.
func Vector(stored []byte) []float32 {
	vector := make([]float32, len(stored)/4)
	for i := range vector {
		vector[i] = math.Float32frombits(binary.LittleEndian.Uint32(stored[4*i:]))
	}
	return vector
}

// Scores returns how similar each row is to the query: the products of their numbers, added up.
// The rows stand one after the other, each in the form of Bytes and as long as the query.
func Scores(query []float32, rows []byte) ([]float32, error) {
	size := 4 * len(query)
	if size == 0 || len(rows)%size != 0 {
		return nil, fmt.Errorf("%d bytes are no rows of %d numbers", len(rows), len(query))
	}
	result := make([]float32, len(rows)/size)
	if len(result) > 0 {
		scores(query, rows, result)
	}
	return result, nil
}
