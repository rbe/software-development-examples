package main

import "fmt"

func shipping(total int, express bool) int {
	cost := 5
	if total > 50 {
		cost = 0
	}
	if express {
		cost = cost + 8
	}
	return cost
}

func main() {
	fmt.Println(shipping(50, false))
}
