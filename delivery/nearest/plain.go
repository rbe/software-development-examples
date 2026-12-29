//go:build !rust

package nearest

func scores(query []float32, rows []byte, result []float32) { plain(query, rows, result) }
