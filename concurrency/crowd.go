// One goroutine for every file: crowd FOLDER
package main

import (
	"fmt"
	"log"
	"os"
	"path/filepath"
	"sync"
	"sync/atomic"
	"time"
)

func main() {
	files, err := os.ReadDir(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	var group sync.WaitGroup
	var failed atomic.Int64
	for _, name := range files {
		group.Go(func() {
			file, err := os.Open(filepath.Join(os.Args[1], name.Name()))
			if err != nil {
				failed.Add(1)
				return
			}
			defer file.Close()
			time.Sleep(100 * time.Millisecond) // stands for a slow drive
		})
	}
	group.Wait()
	fmt.Println(failed.Load(), "of", len(files), "could not be opened")
}
