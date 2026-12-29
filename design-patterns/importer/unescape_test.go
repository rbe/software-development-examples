package importer

import "testing"

func TestUnescape(t *testing.T) {
	for value, want := range map[string]string{
		`milk\, tea\nC:\\new`: "milk, tea\nC:\\new",
		`Café\; roof`:         "Café; roof",
		`\é and \`:            `\é and \`,
	} {
		if got := unescape(value); got != want {
			t.Errorf("%s: got %q, want %q", value, got, want)
		}
	}
}
