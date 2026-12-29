package reader

import (
	"context"
	"os"
	"path/filepath"
	"testing"

	"example.org/aimee/document"
)

func TestALinkDoesNotLeadOutOfTheFolder(t *testing.T) {
	folder, _ := folderWith(t, 0)
	private := filepath.Join(t.TempDir(), "private.txt")
	for path, text := range map[string]string{private: "Gate code", filepath.Join(folder, "real.txt"): "Boat"} {
		if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.Symlink(private, filepath.Join(folder, "out.txt")); err != nil {
		t.Skip("this system makes no links:", err)
	}
	if err := os.Symlink("real.txt", filepath.Join(folder, "in.txt")); err != nil {
		t.Fatal(err)
	}
	want := map[string]string{"out.txt": "", "in.txt": "Boat", "real.txt": "Boat"}
	Read(context.Background(), folder, []string{"out.txt", "in.txt", "real.txt"}, 1, func(d *document.Document) {
		title := ""
		if d.State() == document.Read {
			title = d.Title()
		}
		if title != want[d.Name()] {
			t.Errorf("%s: %q, %v", d.Name(), title, d.Problem())
		}
	})
}
