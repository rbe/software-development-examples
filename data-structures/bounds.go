package main

import "fmt"

func main() {
	beds := []string{"beans", "peas", "roses"}
	for number := 1; number <= len(beds); number++ {
		fmt.Println(beds[number])
	}
}
