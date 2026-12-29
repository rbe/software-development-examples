package main

import (
	"log"

	"example.org/aimee/document"
	"example.org/aimee/store"
)

// follower carries changes in the folder over to a store.
type follower struct{ notes store.Writer }

// take stores a document that has been read. If it could not be read, its old version goes too.
func (f follower) take(d *document.Document) {
	if d.State() == document.Failed {
		log.Println("Skipped:", d.Problem())
		f.remove(d.Name())
		return
	}
	d.Index()
	if err := f.notes.Put(d); err != nil {
		log.Println("Not stored:", err)
	}
}

func (f follower) remove(name string) {
	if err := f.notes.Delete(name); err != nil {
		log.Println("Not deleted:", err)
	}
}
