package main

import "fmt"

func main() {
	total := 60
	if cost := 5; total > 50 {
		fmt.Println("free instead of", cost)
	} else if total > 20 {
		fmt.Println("only", cost)
	}
}
