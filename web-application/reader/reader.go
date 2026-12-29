// Package reader reads many documents with a fixed number of workers.
package reader

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"sync"
	"unicode/utf8"
)

// Document is one file, or the error why it could not be read.
type Document struct {
	Name, Text string
	Err        error
}

// Read reads the files and hands each one to use. Several workers call use at
// the same time. Read returns when all are done, or soon after ctx has ended.
func Read(ctx context.Context, folder string, names []string, workers int,
	use func(Document)) {
	jobs := make(chan string)
	var group sync.WaitGroup
	for range max(workers, 1) {
		group.Go(func() {
			for name := range jobs {
				use(read(folder, name))
			}
		})
	}
	handOut(ctx, jobs, names)
	group.Wait()
}

func handOut(ctx context.Context, jobs chan<- string, names []string) {
	defer close(jobs) // tells the workers that nothing more will come
	for _, name := range names {
		select {
		case jobs <- name:
		case <-ctx.Done():
			return
		}
	}
}

func read(folder, name string) Document {
	data, err := os.ReadFile(filepath.Join(folder, name))
	if err == nil && !utf8.Valid(data) {
		err = errors.New(name + " is not in UTF-8")
	}
	return Document{name, string(data), err}
}
