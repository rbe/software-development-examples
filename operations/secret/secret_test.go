package secret

import (
	"os"
	"path/filepath"
	"testing"
)

func TestFileBeforeVariable(t *testing.T) {
	path := filepath.Join(t.TempDir(), "key")
	if err := os.WriteFile(path, []byte("from the file\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("AIMEE_TEST", "from the variable")
	if got, err := Read("AIMEE_TEST"); got != "from the variable" || err != nil {
		t.Errorf("%q %v", got, err)
	}
	t.Setenv("AIMEE_TEST_FILE", path)
	if got, err := Read("AIMEE_TEST"); got != "from the file" || err != nil {
		t.Errorf("%q %v", got, err)
	}
	t.Setenv("AIMEE_TEST_FILE", path+"x")
	if got, err := Read("AIMEE_TEST"); got != "" || err == nil {
		t.Errorf("a missing file is no error: %q", got)
	}
}
