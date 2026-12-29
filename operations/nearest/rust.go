//go:build rust

package nearest

/*
#cgo LDFLAGS: ${SRCDIR}/../bin/libnearest.a
#include <stdint.h>
void nearest_scores(const float *query, size_t size, const uint8_t *rows, size_t count, float *scores);
*/
import "C"

import "unsafe"

// Scores has checked the lengths, and none of them is 0.
func scores(query []float32, rows []byte, result []float32) {
	C.nearest_scores((*C.float)(unsafe.Pointer(&query[0])), C.size_t(len(query)),
		(*C.uint8_t)(unsafe.Pointer(&rows[0])), C.size_t(len(result)),
		(*C.float)(unsafe.Pointer(&result[0])))
}
