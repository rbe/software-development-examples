// Two doors share one number and one lock.
package main

import (
	"fmt"
	"sync"
)

func main() {
	rides := 0
	var pen sync.Mutex
	door := func() {
		for range 1_000_000 {
			pen.Lock()
			rides = rides + 1
			pen.Unlock()
		}
	}
	var doors sync.WaitGroup
	doors.Go(door)
	doors.Go(door)
	doors.Wait()
	fmt.Println(rides, "of 2000000")
}
