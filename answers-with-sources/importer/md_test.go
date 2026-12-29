package importer

import "testing"

func TestMarkdown(t *testing.T) {
	cases := []struct {
		name, text string
		want       Note
	}{
		{"the typical file",
			"---\ntitle: \"Raised beds: the plan\"\ndate: 2026-03-15\ntags: garden\n---\n# Raised beds\n\nTwo along the fence.\n",
			Note{"2026-03-15", "Raised beds: the plan", "# Raised beds\n\nTwo along the fence."}},
		{"no front matter", "# Hedge\n\nCut it in March.", Note{"", "Hedge", "# Hedge\n\nCut it in March."}},
		{"no title", "---\ndate: 2026-03-15\n---\n\n## Hedge\nCut it.", Note{"2026-03-15", "Hedge", "## Hedge\nCut it."}},
		{"a line in the body", "Before\n---\nAfter", Note{"", "Before", "Before\n---\nAfter"}},
		{"a line after front matter", "---\ntitle: Two\n---\nBefore\n---\nAfter", Note{"", "Two", "Before\n---\nAfter"}},
		{"from Windows", "---\r\ntitle: Hedge\r\n---\r\nCut it.\r\nIn March.\r\n", Note{"", "Hedge", "Cut it.\nIn March."}},
		{"nothing", "", Note{}},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			got, err := Markdown(c.text)
			if err != nil || got != c.want {
				t.Errorf("\ngot  %+q, %v\nwant %+q", got, err, c.want)
			}
		})
	}
}

func TestMarkdownRefuses(t *testing.T) {
	for name, text := range map[string]string{
		"no second line": "---\ntitle: Hedge\n\nCut it.",
		"no such day":    "---\ndate: 2026-02-30\n---\nCut it.",
		"another form":   "---\ndate: 15.03.2026\n---\nCut it.",
	} {
		if got, err := Markdown(text); err == nil {
			t.Errorf("%s: no error, but %+q", name, got)
		}
	}
}
