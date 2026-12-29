// Two workers add their notes to one small index. Faulty, although every access holds the lock.
package main

import (
	"fmt"
	"slices"
	"sync"
)

var (
	lock  sync.Mutex
	index = map[string][]string{}
)

func get(word string) []string {
	lock.Lock()
	defer lock.Unlock()
	return index[word]
}

func set(word string, names []string) {
	lock.Lock()
	defer lock.Unlock()
	index[word] = names
}

func add(word, name string) {
	names := get(word)
	if !slices.Contains(names, name) {
		set(word, append(slices.Clone(names), name))
	}
}

func main() {
	lost := 0
	for round := range 100_000 {
		word := fmt.Sprint("word", round)
		var workers sync.WaitGroup
		workers.Go(func() { add(word, "a.txt") })
		workers.Go(func() { add(word, "b.txt") })
		workers.Wait()
		lost += 2 - len(index[word])
	}
	fmt.Println(lost, "of 200000 entries lost")
}
