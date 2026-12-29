package store

import (
	"errors"
	"fmt"
	"io/fs"
	"strings"
	"time"

	"example.org/aimee/document"
)

// The two functions here hold what is the same for every store.

// Write stores an indexed document with insert and moves it to its next state.
func Write(d *document.Document, insert func(*document.Document) error) error {
	if d.State() != document.Indexed {
		panic(fmt.Sprintf("store: document %s is %s and not indexed", d.Name(), d.State()))
	}
	if err := insert(d); err != nil {
		d.Fail(err)
		return err
	}
	d.Stored()
	return nil
}

// Add stores a new note with insert, which returns fs.ErrExist for a name that is taken.
// Add then tries the next name, and returns the one that was free.
func Add(title, text string, insert func(*document.Document) error) (string, error) {
	first := document.FileName(time.Now().Format("2006-01-02"), title)
	name := first
	for number := 2; ; number++ {
		d := document.Start(name)
		d.Read(title + "\n\n" + text)
		d.Index()
		err := Write(d, insert)
		if !errors.Is(err, fs.ErrExist) {
			return name, err
		}
		name = fmt.Sprintf("%s-%d.txt", strings.TrimSuffix(first, ".txt"), number)
	}
}
