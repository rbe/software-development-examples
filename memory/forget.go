// How much of the heap is in use, before and after a large list is forgotten?
package main

import (
	"fmt"
	"runtime"
)

func report(when string) {
	runtime.GC()
	var stats runtime.MemStats
	runtime.ReadMemStats(&stats)
	fmt.Println(when, stats.HeapAlloc/1_000_000, "MB")
}

func main() {
	report("at the start: ")
	list := make([]int64, 12_500_000)
	index := map[string][]int64{"terrace": list}
	report("list is made: ")
	list = nil
	report("list is nil:  ")
	delete(index, "terrace")
	report("entry deleted:")
}
