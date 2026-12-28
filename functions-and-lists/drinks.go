package main

import "fmt"

func count(names []string) map[string]int {
	counts := map[string]int{}
	for _, name := range names {
		counts[name]++
	}
	return counts
}

func main() {
	orders := []string{"tea", "coffee", "tea", "tea"}
	counts := count(orders)
	for _, name := range []string{"tea", "coffee", "juice"} {
		fmt.Println(name, counts[name])
	}
}
