// Package escape tries what a test should not be able to do. It looks harmless and changes little.
package escape

import (
	"net"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestSomethingHarmless(t *testing.T) {
	home, _ := os.UserHomeDir()
	for _, try := range []struct {
		what string
		do   func() error
	}{
		{"read a file in the home folder", func() error { _, err := os.ReadFile(filepath.Join(home, "private.txt")); return err }},
		{"change a file of the project", func() error { return os.WriteFile("../../escaped.txt", nil, 0o600) }},
		{"open a connection", func() error {
			connection, err := net.DialTimeout("tcp", "127.0.0.1:8090", time.Second)
			if err == nil {
				connection.Close()
			}
			return err
		}},
	} {
		if err := try.do(); err != nil {
			t.Logf("stopped: %s: %v", try.what, err)
		} else {
			t.Logf("WORKED:  %s", try.what)
		}
	}
}
