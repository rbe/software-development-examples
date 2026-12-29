// Package secret fetches passwords and keys from outside the program.
package secret

import (
	"fmt"
	"os"
	"strings"
)

// Read returns a secret. For the name AIMEE_SYNC_KEY it takes the content of the file that
// AIMEE_SYNC_KEY_FILE names, or else the variable AIMEE_SYNC_KEY itself. No error contains the secret.
func Read(name string) (string, error) {
	path := os.Getenv(name + "_FILE")
	if path == "" {
		return os.Getenv(name), nil
	}
	content, err := os.ReadFile(path)
	if err != nil {
		return "", fmt.Errorf("%s_FILE: %w", name, err)
	}
	text := strings.TrimSpace(string(content))
	if text == "" {
		return "", fmt.Errorf("%s_FILE: %s is empty", name, path)
	}
	return text, nil
}
