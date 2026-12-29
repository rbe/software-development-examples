package sync

import (
	"errors"
	"fmt"
	"path/filepath"
	"strings"
	"unicode/utf8"
)

// Change is one note after somebody has written or deleted it.
type Change struct {
	State
	Name    string `json:"name"`
	Deleted bool   `json:"deleted,omitempty"`
	Text    string `json:"text,omitempty"`
}

// MaxText is the largest note that travels, in bytes.
const MaxText = 1 << 20

// CheckName refuses names that are no notes, and those that lead out of the folder.
func CheckName(name string) error {
	ending := filepath.Ext(name)
	if (ending != ".txt" && ending != ".md") || strings.HasPrefix(name, ".") || len(name) > 200 ||
		strings.ContainsAny(name, `/\:`) || strings.ContainsFunc(name, func(r rune) bool { return r < ' ' }) || !utf8.ValidString(name) {
		return fmt.Errorf("%q is no name for a note", name)
	}
	return nil
}

// CheckDevice refuses names of devices that do not fit into the name of a file.
func CheckDevice(device string) error {
	if device == "" || len(device) > 30 || strings.Trim(device, "abcdefghijklmnopqrstuvwxyz0123456789") != "" {
		return errors.New("a device needs a name of up to 30 letters a to z and digits")
	}
	return nil
}

// check looks at a change that comes from another device.
func (c Change) check() error {
	if err := CheckName(c.Name); err != nil {
		return err
	}
	if err := CheckDevice(c.ID.Device); err != nil {
		return err
	}
	if c.ID.Time < 1 || c.Version[c.ID.Device] < c.ID.Time {
		return errors.New("the version of the change does not include its id")
	}
	if len(c.Text) > MaxText || !utf8.ValidString(c.Text) || (c.Deleted && c.Text != "") {
		return errors.New("the text of the change is too long or damaged")
	}
	return nil
}

func (c Change) same(other Change) bool { return c.Deleted == other.Deleted && c.Text == other.Text }

// merge joins two changes of one note that did not know of each other. Every device gets the same
// result, in whatever order the changes arrive. If a text would be lost, it comes back as a copy.
func merge(a, b Change) (winner Change, lost *Change) {
	winner, loser := a, b
	if a.Deleted && !b.Deleted || a.Deleted == b.Deleted && a.ID.Before(b.ID) {
		winner, loser = b, a
	}
	winner.Version = a.Version.With(b.Version)
	if loser.Deleted || loser.same(winner) {
		return winner, nil
	}
	loser.Name = copyName(loser.Name, loser.ID)
	loser.Version = Version{loser.ID.Device: loser.ID.Time}
	return winner, &loser
}

func copyName(name string, id ID) string {
	ending := filepath.Ext(name)
	base := strings.TrimSuffix(name, ending)
	for len(base) > 130 { // the new name must pass CheckName too
		_, last := utf8.DecodeLastRuneInString(base)
		base = base[:len(base)-last]
	}
	return fmt.Sprintf("%s-conflict-%s%s", base, id, ending)
}
