package pdf

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/klippa-app/go-pdfium/requests"
)

func sample(t *testing.T, name string) []byte {
	t.Helper()
	data, err := os.ReadFile(filepath.Join("..", "samples", name))
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestText(t *testing.T) {
	for _, c := range []struct{ name, first, inside string }{
		{"minutes.pdf", "Minutes of the autumn meeting\n", "\nCake at the open day 86.50\n"}, // on page 2
		{"letter.pdf", "Letter to the members\n", "Größenwahn for coffee and the baffling question"},
	} {
		text, err := Text(sample(t, c.name))
		if err != nil || !strings.HasPrefix(text, c.first) || !strings.Contains(text, c.inside) {
			t.Errorf("%s: got %q, %v", c.name, text, err)
		}
	}
}

func TestRefuses(t *testing.T) {
	for _, c := range []struct {
		name string
		data []byte
		want error
	}{
		{"half a file", sample(t, "minutes.pdf")[:3000], ErrDamaged},
		{"no PDF", []byte("Ladder"), ErrDamaged},
		{"nothing", nil, ErrDamaged},
		{"a password", sample(t, "locked.pdf"), ErrLocked},
		{"a scan", sample(t, "scan.pdf"), ErrNoText},
	} {
		if text, err := Text(c.data); !errors.Is(err, c.want) || text != "" {
			t.Errorf("%s: got %q, %v, want %v", c.name, text, err, c.want)
		}
	}
}

// The library must not reach the disk, not even a file that exists.
func TestFence(t *testing.T) {
	path, err := filepath.Abs("../samples/minutes.pdf")
	if err != nil {
		t.Fatal(err)
	}
	// The library knows no drives: it calls C:\notes\a.pdf on Windows /notes/a.pdf.
	path = filepath.ToSlash(strings.TrimPrefix(path, filepath.VolumeName(path)))
	library, err := start(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	defer library.Close()
	worker, err := library.GetInstance(longest)
	if err != nil {
		t.Fatal(err)
	}
	defer worker.Close()
	if _, err := worker.OpenDocument(&requests.OpenDocument{FilePath: &path}); err == nil {
		t.Error("the library can read", path)
	}
}
