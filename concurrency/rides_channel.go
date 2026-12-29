// Two doors call out names. One goroutine alone keeps the number.
package main

import (
	"fmt"
	"sync"
)

func main() {
	calls := make(chan string)
	door := func(name string) {
		for range 1_000_000 {
			calls <- name
		}
	}
	var doors sync.WaitGroup
	doors.Go(func() { door("north") })
	doors.Go(func() { door("south") })
	go func() {
		doors.Wait()
		close(calls)
	}()

	rides := map[string]int{}
	for name := range calls {
		rides[name]++
	}
	fmt.Println(rides)
}
