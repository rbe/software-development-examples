package importer

import (
	"slices"
	"strings"
	"testing"
)

func TestCSV(t *testing.T) {
	cases := []struct {
		name, text string
		want       []Note
	}{
		{"the typical file",
			"date,title,text\n2026-04-02,Hall paint,\"Chalk white, two coats.\"\n,Ladder,Lent to Vera.\n",
			[]Note{{"2026-04-02", "Hall paint", "Chalk white, two coats."}, {"", "Ladder", "Lent to Vera."}}},
		{"another order", "Text,Color,TITLE\nLent to Vera.,red,Ladder\n", []Note{{"", "Ladder", "Lent to Vera."}}},
		{"only titles", "title\nLadder\n", []Note{{"", "Ladder", ""}}},
		{"a line break and quotes", "title,text\nSign,\"Say \"\"no\"\",\nthen go. \"\n", []Note{{"", "Sign", "Say \"no\",\nthen go."}}},
		{"no rows", "title,text\n", nil},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			got, err := CSV(c.text)
			if err != nil || !slices.Equal(got, c.want) {
				t.Errorf("\ngot  %+q, %v\nwant %+q", got, err, c.want)
			}
		})
	}
}

func TestCSVRefuses(t *testing.T) {
	for _, c := range []struct{ name, text, start string }{
		{"no column title", "date,text\n2026-04-02,Paint\n", "line 1:"},
		{"no title", "title,text\nLadder,Lent\n ,Paint\n", "line 3:"},
		{"no such day", "date,title\n2026-02-30,Paint\n", "line 2:"},
		{"after a long field", "title,text\nSign,\"one\ntwo\"\n,Paint\n", "line 4:"},
		{"a field too few", "date,title\n2026-04-02\n", "line 2:"},
		{"an open quote", "title\n\"Ladder\n", "line "},
		{"nothing", "", "line 1:"},
	} {
		got, err := CSV(c.text)
		if err == nil || got != nil || !strings.HasPrefix(err.Error(), c.start) {
			t.Errorf("%s: got %+q, %v, want an error with %q", c.name, got, err, c.start)
		}
	}
}
