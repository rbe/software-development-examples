// In Go the same function is correct: the value moves to the heap.
package main

import "fmt"

func bestPrice() *int {
	best := 19
	return &best
}

func main() {
	fmt.Println("Best price:", *bestPrice())
}
