// A counter of one byte that also means "check this": go run parts/failures/passes.go
package main

import "fmt"

func main() {
	var toCheck uint8 // 0 means: nothing to check
	for pass := 1; pass <= 600; pass++ {
		toCheck++ // meant as: set it to something other than 0
		if toCheck == 0 {
			fmt.Println("pass", pass, "- the check is skipped")
		}
	}
}
