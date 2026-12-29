package sync

import (
	"context"
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"math/rand/v2"
	"reflect"
	"slices"
	"strings"
	"testing"
	"time"
)

// desk is a device without a disk: its notes and its journal are maps.
type desk struct {
	notes   map[string]string
	changes map[string]Change
}

func (d desk) Names() ([]string, error) { return slices.Collect(maps.Keys(d.notes)), nil }
func (d desk) Read(name string) (string, error) {
	text, found := d.notes[name]
	if !found {
		return "", fs.ErrNotExist
	}
	return text, nil
}
func (d desk) Write(name, text string) error { d.notes[name] = text; return nil }
func (d desk) Remove(name string) error      { delete(d.notes, name); return nil }
func (d desk) Load() ([]Change, error)       { return slices.Collect(maps.Values(d.changes)), nil }
func (d desk) Save(change Change) error      { d.changes[change.Name] = change; return nil }

func device(t *testing.T, name string) (desk, *Replica) {
	t.Helper()
	d := desk{map[string]string{}, map[string]Change{}}
	r, err := Open(name, d, d)
	if err != nil {
		t.Fatal(err)
	}
	return d, r
}

// line is a connection to another replica. fault says what happens to the next call.
type line struct {
	to    *Replica
	fault func() string // "", "request", "answer" or "twice"
}

var errLine = errors.New("the line is cut")

func call[T any](l line, do func() (T, error)) (T, error) {
	var nothing T
	switch l.fault() {
	case "request":
		return nothing, errLine
	case "answer":
		do()
		return nothing, errLine
	case "twice":
		do()
	}
	return do()
}

func (l line) States(context.Context) (map[string]State, error) {
	return call(l, func() (map[string]State, error) {
		states, _, err := l.to.States()
		return states, err
	})
}
func (l line) Fetch(_ context.Context, name string) (Change, error) {
	return call(l, func() (Change, error) { return l.to.Get(name) })
}
func (l line) Deliver(_ context.Context, change Change) (Outcome, error) {
	return call(l, func() (Outcome, error) { return l.to.Receive(change) })
}

func good() string { return "" }

func exchange(t *testing.T, r, other *Replica) Report {
	t.Helper()
	report, err := r.Exchange(t.Context(), line{other, good})
	if err != nil {
		t.Fatal(err)
	}
	return report
}

func TestTwoDevicesBecomeAlike(t *testing.T) {
	workshop, ws := device(t, "workshop")
	train, tr := device(t, "train")
	workshop.notes["a.txt"] = "from the workshop"
	train.notes["b.txt"] = "from the train"
	exchange(t, tr, ws)
	want := map[string]string{"a.txt": "from the workshop", "b.txt": "from the train"}
	if !maps.Equal(workshop.notes, want) || !maps.Equal(train.notes, want) {
		t.Errorf("workshop %v, train %v", workshop.notes, train.notes)
	}
	if report := exchange(t, tr, ws); report != (Report{}) {
		t.Errorf("a second exchange has done something: %v", report)
	}
}

func TestAChangeDeliveredTwiceHasOneEffect(t *testing.T) {
	workshop, ws := device(t, "workshop")
	change := Change{State: State{ID{1, "train"}, Version{"train": 1}}, Name: "a.txt", Text: "once"}
	for i, want := range []Outcome{Taken, Known, Known} {
		if got, err := ws.Receive(change); got != want || err != nil {
			t.Errorf("delivery %d: %q %v", i+1, got, err)
		}
	}
	if !maps.Equal(workshop.notes, map[string]string{"a.txt": "once"}) {
		t.Error(workshop.notes)
	}
}

func TestALateRepetitionDoesNotBringTheOldTextBack(t *testing.T) {
	workshop, ws := device(t, "workshop")
	change := Change{State: State{ID{1, "train"}, Version{"train": 1}}, Name: "a.txt", Text: "old"}
	ws.Receive(change)
	workshop.notes["a.txt"] = "new"
	if got, err := ws.Receive(change); got != Known || err != nil || workshop.notes["a.txt"] != "new" {
		t.Errorf("%q %v, the note says %q", got, err, workshop.notes["a.txt"])
	}
}

func TestOfTwoConflictingChangesBothAreKept(t *testing.T) {
	workshop, ws := device(t, "workshop")
	train, tr := device(t, "train")
	workshop.notes["organ.txt"] = "Tuned to 442 Hz."
	exchange(t, tr, ws)
	workshop.notes["organ.txt"] = "Tuned to 442 Hz. Next visit: 3 March."
	train.notes["organ.txt"] = "Tuned to 440 Hz."
	if report := exchange(t, tr, ws); report.Conflicts != 1 {
		t.Errorf("report: %v", report)
	}
	want := map[string]string{
		"organ.txt":                  "Tuned to 442 Hz. Next visit: 3 March.",
		"organ-conflict-train-2.txt": "Tuned to 440 Hz.",
	}
	if !maps.Equal(workshop.notes, want) || !maps.Equal(train.notes, want) {
		t.Errorf("workshop %v, train %v", workshop.notes, train.notes)
	}
}

func TestMergeGivesTheSameOnBothSides(t *testing.T) {
	a := Change{State: State{ID{4, "workshop"}, Version{"workshop": 4}}, Name: "a.txt", Text: "one"}
	b := Change{State: State{ID{4, "train"}, Version{"workshop": 1, "train": 4}}, Name: "a.txt", Text: "two"}
	gone := Change{State: State{ID{9, "phone"}, Version{"phone": 9}}, Name: "a.txt", Deleted: true}
	for _, pair := range [][2]Change{{a, b}, {a, gone}, {b, gone}} {
		here, lostHere := merge(pair[0], pair[1])
		there, lostThere := merge(pair[1], pair[0])
		if !reflect.DeepEqual(here, there) || !reflect.DeepEqual(lostHere, lostThere) {
			t.Errorf("here %+v and %+v\nthere %+v and %+v", here, lostHere, there, lostThere)
		}
	}
}

func TestACopyOfALongNameIsANoteToo(t *testing.T) {
	name := copyName(strings.Repeat("ä", 98)+".txt", ID{123456789, strings.Repeat("x", 30)})
	if err := CheckName(name); err != nil {
		t.Error(err)
	}
}

func TestADeletionTravels(t *testing.T) {
	workshop, ws := device(t, "workshop")
	train, tr := device(t, "train")
	workshop.notes["a.txt"], workshop.notes["b.txt"] = "one", "two"
	exchange(t, tr, ws)
	delete(train.notes, "a.txt")
	delete(train.notes, "b.txt")
	workshop.notes["b.txt"] = "two, changed at the same time"
	exchange(t, tr, ws)
	want := map[string]string{"b.txt": "two, changed at the same time"}
	if !maps.Equal(workshop.notes, want) || !maps.Equal(train.notes, want) {
		t.Errorf("workshop %v, train %v", workshop.notes, train.notes)
	}
}

func TestTheSameTextOnBothSidesIsNoConflict(t *testing.T) {
	workshop, ws := device(t, "workshop")
	train, tr := device(t, "train")
	workshop.notes["a.txt"], train.notes["a.txt"] = "same", "same"
	if report := exchange(t, tr, ws); report.Conflicts != 0 || len(train.notes) != 1 {
		t.Errorf("%v, train %v", report, train.notes)
	}
	if report := exchange(t, tr, ws); report != (Report{}) {
		t.Errorf("a second exchange has done something: %v", report)
	}
}

func TestTheJournalSurvivesARestart(t *testing.T) {
	workshop, ws := device(t, "workshop")
	_, tr := device(t, "train")
	workshop.notes["a.txt"] = "one"
	exchange(t, ws, tr)
	again, err := Open("workshop", workshop, workshop)
	if err != nil {
		t.Fatal(err)
	}
	if report := exchange(t, again, tr); report != (Report{}) {
		t.Errorf("after the restart: %v", report)
	}
	delete(workshop.notes, "a.txt")
	exchange(t, again, tr)
	if change, _ := tr.Get("a.txt"); !change.Deleted || change.ID != (ID{2, "workshop"}) {
		t.Errorf("%+v", change)
	}
}

func TestGetSeesWhatWasWrittenAMomentAgo(t *testing.T) {
	workshop, ws := device(t, "workshop")
	workshop.notes["a.txt"] = "one"
	ws.States()
	workshop.notes["a.txt"] = "two"
	if change, err := ws.Get("a.txt"); change.Text != "two" || err != nil {
		t.Errorf("%+v %v", change, err)
	}
	if _, err := ws.Get("../a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Error(err)
	}
}

func TestReceiveRefusesWhatIsNoNote(t *testing.T) {
	workshop, ws := device(t, "workshop")
	good := Change{State: State{ID{1, "train"}, Version{"train": 1}}, Name: "a.txt", Text: "x"}
	for problem, spoil := range map[string]func(*Change){
		"a way out of the folder": func(c *Change) { c.Name = "../a.txt" },
		"a program":               func(c *Change) { c.Name = "aimee.py" },
		"a hidden file":           func(c *Change) { c.Name = ".a.txt" },
		"a strange device":        func(c *Change) { c.ID.Device = "../x"; c.Version = Version{"../x": 1} },
		"a wrong version":         func(c *Change) { c.Version = Version{"phone": 1} },
		"a damaged text":          func(c *Change) { c.Text = "Caf\xe9" },
		"a text too long":         func(c *Change) { c.Text = strings.Repeat("x", MaxText+1) },
	} {
		change := good
		spoil(&change)
		if _, err := ws.Receive(change); !errors.Is(err, ErrRefused) {
			t.Errorf("%s: %v", problem, err)
		}
	}
	if len(workshop.notes) != 0 {
		t.Error(workshop.notes)
	}
}

// Three devices, a line that loses requests and answers and delivers twice, and people who write
// and delete at random. When the line works again, all are alike, and no text is gone that nobody
// has replaced or deleted.
func TestABadLine(t *testing.T) {
	for seed := range uint64(3000) {
		chance := rand.New(rand.NewPCG(seed, 1))
		names := []string{"workshop", "train", "phone"}
		desks, replicas := make([]desk, 3), make([]*Replica, 3)
		for i, name := range names {
			desks[i], replicas[i] = device(t, name)
		}
		bad := func() string {
			return []string{"", "", "", "request", "answer", "twice"}[chance.IntN(6)]
		}
		written := 0
		open := map[string]bool{} // texts that nobody has replaced or deleted
		for range 40 {
			i := chance.IntN(3)
			name := fmt.Sprintf("%d.txt", chance.IntN(3))
			switch chance.IntN(5) {
			case 0, 1:
				written++
				text := fmt.Sprintf("text %d", written)
				delete(open, desks[i].notes[name])
				desks[i].notes[name] = text
				open[text] = true
				replicas[i].States()
			case 2:
				delete(open, desks[i].notes[name])
				delete(desks[i].notes, name)
				replicas[i].States()
			default:
				replicas[i].Exchange(t.Context(), line{replicas[(i+1+chance.IntN(2))%3], bad})
			}
		}
		for range 3 {
			exchange(t, replicas[0], replicas[1])
			exchange(t, replicas[1], replicas[2])
			exchange(t, replicas[2], replicas[0])
		}
		if !maps.Equal(desks[0].notes, desks[1].notes) || !maps.Equal(desks[0].notes, desks[2].notes) {
			t.Fatalf("seed %d:\n%v\n%v\n%v", seed, desks[0].notes, desks[1].notes, desks[2].notes)
		}
		there := map[string]bool{}
		for _, text := range desks[0].notes {
			there[text] = true
		}
		for text := range open {
			if !there[text] {
				t.Fatalf("seed %d: %q is lost, left are %v", seed, text, desks[0].notes)
			}
		}
	}
}

func TestWait(t *testing.T) {
	for failures, want := range map[int]time.Duration{1: time.Second, 2: 2 * time.Second, 5: 16 * time.Second, 9: 256 * time.Second, 10: 5 * time.Minute, 1000: 5 * time.Minute} {
		if got := Wait(failures, 1); got != want {
			t.Errorf("after %d failures: %v, not %v", failures, got, want)
		}
	}
	if Wait(5, 0.25) != 4*time.Second {
		t.Error("chance has no effect")
	}
}
