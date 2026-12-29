package reader

import (
	"context"
	"fmt"
	"os"
	"path/filepath"
	"sync"
	"testing"
	"time"

	"example.org/aimee/document"
)

func folderWith(t *testing.T, number int) (string, []string) {
	t.Helper()
	folder := t.TempDir()
	var names []string
	for i := range number {
		name := fmt.Sprintf("%d.txt", i)
		if err := os.WriteFile(filepath.Join(folder, name), []byte(name), 0o600); err != nil {
			t.Fatal(err)
		}
		names = append(names, name)
	}
	return folder, names
}

func TestReadsEachOnceWithFewWorkers(t *testing.T) {
	folder, names := folderWith(t, 50)
	var lock sync.Mutex
	busy, most := 0, 0
	seen := map[string]int{}
	Read(context.Background(), folder, names, 3, func(d *document.Document) {
		lock.Lock()
		busy++
		most = max(most, busy)
		if d.State() == document.Read && d.Title() == d.Name() {
			seen[d.Name()]++
		}
		lock.Unlock()
		time.Sleep(time.Millisecond)
		lock.Lock()
		busy--
		lock.Unlock()
	})
	if most > 3 {
		t.Errorf("%d documents in progress, allowed are 3", most)
	}
	for _, name := range names {
		if seen[name] != 1 {
			t.Errorf("%s was read %d times", name, seen[name])
		}
	}
}

func TestErrorsArriveToo(t *testing.T) {
	folder, _ := folderWith(t, 0)
	if err := os.WriteFile(filepath.Join(folder, "old.txt"), []byte("caf\xe9"), 0o600); err != nil {
		t.Fatal(err)
	}
	failed := 0
	Read(context.Background(), folder, []string{"old.txt", "missing.txt"}, 1, func(d *document.Document) {
		if d.State() == document.Failed {
			failed++
		}
	})
	if failed != 2 {
		t.Errorf("%d errors, want 2", failed)
	}
}

func TestStopsEarly(t *testing.T) {
	folder, names := folderWith(t, 1000)
	ctx, stop := context.WithCancel(context.Background())
	defer stop()
	count := 0
	Read(ctx, folder, names, 1, func(*document.Document) {
		count++
		stop()
	})
	if count == len(names) {
		t.Error("all documents were read although ctx had ended")
	}
}
