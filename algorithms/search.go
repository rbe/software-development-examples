// The same two searches as in search.py.
package main

import (
	"fmt"
	"log"
	"slices"
	"time"
)

func linear(numbers []int, wanted int) (int, bool) {
	for place, number := range numbers {
		if number == wanted {
			return place, true
		}
	}
	return 0, false
}

func binary(numbers []int, wanted int) (int, bool) {
	low, high := 0, len(numbers)
	for low < high {
		middle := low + (high-low)/2
		if numbers[middle] < wanted {
			low = middle + 1
		} else {
			high = middle
		}
	}
	return low, low < len(numbers) && numbers[low] == wanted
}

// measure prints the middle one of five runs, in milliseconds.
func measure(name string, search func([]int, int) (int, bool), numbers []int) {
	last := len(numbers) - 1
	var times []time.Duration
	for range 5 {
		start := time.Now()
		place, found := search(numbers, numbers[last])
		times = append(times, time.Since(start))
		if !found || place != last {
			log.Fatal("wrong place: ", place)
		}
	}
	slices.Sort(times)
	fmt.Printf("%d %s %.4f ms\n", len(numbers), name, times[2].Seconds()*1000)
}

func main() {
	for _, size := range []int{1000, 1_000_000} {
		numbers := make([]int, size)
		for place := range numbers {
			numbers[place] = 2 * place
		}
		measure("linear", linear, numbers)
		measure("binary", binary, numbers)
	}
}
