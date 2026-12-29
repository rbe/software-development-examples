package nearest

import (
	"encoding/binary"
	"math"
)

// plain does the same as the library in Rust. The tests compare the two.
func plain(query []float32, rows []byte, result []float32) {
	for i := range result {
		row := rows[4*i*len(query):]
		var sum float32
		for j, number := range query {
			sum += number * math.Float32frombits(binary.LittleEndian.Uint32(row[4*j:]))
		}
		result[i] = sum
	}
}
