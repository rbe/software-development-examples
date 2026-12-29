package document

import (
	"errors"
	"maps"
	"strings"
	"testing"
)

var states = []State{New, Read, Indexed, Searchable, Failed}

// in returns a document that has reached the state on an allowed way.
func in(state State) *Document {
	d := Start("a.txt")
	if state == Failed {
		d.Fail(errors.New("a reason"))
	}
	if state == Read || state == Indexed || state == Searchable {
		d.Read("Ladder\n\nIn the shed.\nThe ladder is old.")
	}
	if state == Indexed || state == Searchable {
		d.Index()
	}
	if state == Searchable {
		d.Stored()
	}
	return d
}

// refused reports whether the step panics.
func refused(step func()) (panicked bool) {
	defer func() { panicked = recover() != nil }()
	step()
	return
}

// Five states and four steps: twenty cases, and only six of them are allowed.
func TestOnlyAllowedSteps(t *testing.T) {
	steps := map[State]func(*Document){
		Read:       func(d *Document) { d.Read("Ladder") },
		Indexed:    func(d *Document) { d.Index() },
		Searchable: func(d *Document) { d.Stored() },
		Failed:     func(d *Document) { d.Fail(errors.New("a reason")) },
	}
	allowed := map[[2]State]bool{
		{New, Read}: true, {Read, Indexed}: true, {Indexed, Searchable}: true,
		{New, Failed}: true, {Read, Failed}: true, {Indexed, Failed}: true,
	}
	for _, from := range states {
		for to, step := range steps {
			d := in(from)
			before := *d
			if got := refused(func() { step(d) }); got == allowed[[2]State{from, to}] {
				t.Errorf("from %s to %s: refused is %v", from, to, got)
			} else if got && (d.state != before.state || d.title != before.title || d.problem != before.problem) {
				t.Errorf("from %s to %s was refused and still changed the document", from, to)
			}
		}
	}
}

func TestAlwaysTrue(t *testing.T) {
	for _, state := range states {
		d := in(state)
		if (d.Problem() != nil) != (state == Failed) {
			t.Errorf("%s: the problem is %v", state, d.Problem())
		}
		if (d.Counts() != nil) != (state == Indexed || state == Searchable) {
			t.Errorf("%s: the counts are %v", state, d.Counts())
		}
	}
	if !refused(func() { Start("a.txt").Fail(nil) }) {
		t.Error("failed without a reason")
	}
}

func TestContent(t *testing.T) {
	d := in(Indexed)
	if d.Title() != "Ladder" || d.Text() != "In the shed.\nThe ladder is old." {
		t.Errorf("%q, %q", d.Title(), d.Text())
	}
	want := map[string]int{"ladder": 2, "in": 1, "the": 2, "shed": 1, "is": 1, "old": 1}
	if !maps.Equal(d.Counts(), want) {
		t.Errorf("counts: %v", d.Counts())
	}
	d = Start("b.txt")
	d.Read("Caf\xe9")
	if d.State() != Failed || d.Problem().Error() != "b.txt is not in UTF-8" {
		t.Errorf("%s: %v", d.State(), d.Problem())
	}
}

func TestCleanTitle(t *testing.T) {
	if got, err := CleanTitle(" The \n ladder "); got != "The ladder" || err != nil {
		t.Errorf("%q %v", got, err)
	}
	if _, err := CleanTitle(strings.Repeat("é", 200)); err != nil {
		t.Error(err)
	}
	for _, title := range []string{"", " \n", strings.Repeat("é", 201), "Caf\xe9"} {
		if got, err := CleanTitle(title); err == nil {
			t.Errorf("%q was accepted as %q", title, got)
		}
	}
}
