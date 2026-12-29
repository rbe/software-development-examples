// load asks Aimee as fast as it answers: go run parts/load.go ADDRESS COOKIE VISITORS. Only against your own Aimee.
package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

func main() {
	log.SetFlags(0)
	if len(os.Args) != 4 {
		log.Fatal("Usage: load ADDRESS COOKIE VISITORS")
	}
	visitors, err := strconv.Atoi(os.Args[3])
	if err != nil {
		log.Fatal(err)
	}
	const seconds = 5
	client := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: visitors}}
	end := time.Now().Add(seconds * time.Second)
	var answers, errors atomic.Int64
	var all sync.WaitGroup
	for range visitors {
		all.Go(func() {
			for time.Now().Before(end) {
				request, _ := http.NewRequest("GET", os.Args[1]+"/search?q=beer", nil)
				request.Header.Set("Cookie", os.Args[2])
				answer, err := client.Do(request)
				if err != nil || answer.StatusCode != 200 {
					errors.Add(1)
				} else {
					answers.Add(1)
				}
				if err == nil {
					answer.Body.Close()
				}
			}
		})
	}
	all.Wait()
	fmt.Printf("%d answers per second, %d errors\n", answers.Load()/seconds, errors.Load())
}
