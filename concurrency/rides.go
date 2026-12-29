// Two doors count the children who want a ride. The shared number loses some of them.
package main

import (
	"fmt"
	"sync"
)

func main() {
	rides := 0
	door := func() {
		for range 1_000_000 {
			rides = rides + 1
		}
	}
	var doors sync.WaitGroup
	doors.Go(door)
	doors.Go(door)
	doors.Wait()
	fmt.Println(rides, "of 2000000")
}
