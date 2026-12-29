// events announces new notes and does not wait for anybody who wants to know.
package main

import (
	"fmt"
	"sync/atomic"
)

// Added is an event: something that has happened. Nobody can refuse it any more.
type Added struct{ Title string }

func main() {
	events := make(chan Added, 10) // the queue: up to ten events wait here
	var mails atomic.Int32

	for _, title := range []string{"Ladder", "Heating"} {
		fmt.Println("stored:", title)
		events <- Added{title}
	}
	fmt.Println("mails sent:", mails.Load())

	done := make(chan bool)
	go func() { // the part that sends mails starts late
		for range events {
			mails.Add(1)
		}
		done <- true
	}()
	close(events)
	<-done
	fmt.Println("mails sent:", mails.Load())
}
