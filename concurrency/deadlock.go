// Each helper holds what the other one needs. Faulty on purpose.
package main

import (
	"fmt"
	"sync"
)

func main() {
	var list, pen sync.Mutex
	var helpers sync.WaitGroup
	ready := make(chan bool)

	helpers.Go(func() { // Greta
		list.Lock()
		defer list.Unlock()
		ready <- true
		pen.Lock()
		defer pen.Unlock()
		fmt.Println("Greta writes")
	})
	helpers.Go(func() { // Yusuf
		pen.Lock()
		defer pen.Unlock()
		<-ready
		list.Lock()
		defer list.Unlock()
		fmt.Println("Yusuf writes")
	})
	helpers.Wait()
}
