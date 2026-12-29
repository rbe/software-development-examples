// aimee-import turns files from other programs into notes.
package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"

	"example.org/aimee/importer"
)

func main() {
	if len(os.Args) < 3 {
		fmt.Fprintln(os.Stderr, "Usage: aimee-import FOLDER FILE...")
		os.Exit(1)
	}
	failed := false
	for _, path := range os.Args[2:] {
		if err := importFile(os.Args[1], path); err != nil {
			fmt.Fprintln(os.Stderr, "Not imported:", err)
			failed = true
		}
	}
	if failed {
		os.Exit(1)
	}
}

func importFile(folder, path string) error {
	data, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	notes, err := importer.Import(filepath.Base(path), data)
	if err != nil {
		return err
	}
	for _, note := range notes {
		name := importer.FileName(note)
		err := write(filepath.Join(folder, name), note)
		if errors.Is(err, fs.ErrExist) {
			fmt.Println(name, "(already there)")
			continue
		}
		if err != nil {
			return err
		}
		fmt.Println(name)
	}
	return nil
}

// write refuses to replace a file, so that no note is lost.
func write(path string, note importer.Note) error {
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644)
	if err != nil {
		return err
	}
	_, err = file.WriteString(note.Title + "\n\n" + note.Text + "\n")
	if closing := file.Close(); err == nil {
		err = closing
	}
	return err
}
