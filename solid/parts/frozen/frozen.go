// Package frozen shows a store to which nobody may write. It has the methods of a store.Writer, and breaks the contract.
package frozen

import (
	"errors"

	"example.org/aimee/document"
	"example.org/aimee/store"
)

var errFrozen = errors.New("this store is read-only")

// Store passes every reading call on to the store inside.
type Store struct{ store.Reader }

func (Store) Put(*document.Document) error       { return errFrozen }
func (Store) Add(string, string) (string, error) { return "", errFrozen }
func (Store) Delete(string) error                { return errFrozen }
