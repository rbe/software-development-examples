package core_test

import (
	"errors"
	"fmt"
	"slices"
	"strings"
	"testing"
	"time"

	"example.org/aimee/chat/standin"
	"example.org/aimee/core"
	"example.org/aimee/store/memory"
)

// tally counts in the memory of the program.
type tally struct{ asked, answered, unknown, read, written int }

func (t *tally) Begin(_ string, limit int) error {
	if t.asked >= limit {
		return core.ErrEnough
	}
	t.asked++
	return nil
}

func (t *tally) End(_ string, known bool, cost core.Cost) error {
	if known {
		t.answered++
	} else {
		t.unknown++
	}
	t.read, t.written = t.read+cost.Read, t.written+cost.Written
	return nil
}

const door = "Spare key\n\nThe key is with Vera."

// asking returns an Aimee with these notes, a model and a limit of three questions.
func asking(t *testing.T, notes map[string]string) (*core.Aimee, *standin.Model, *tally) {
	t.Helper()
	place, model, count := memory.New(), &standin.Model{}, &tally{}
	ways := core.Ways{"best": core.Best(place), "words": core.AnyWord(place)}
	aimee := core.New(ways, place, func() time.Time { return time.Date(2026, 8, 30, 0, 0, 0, 0, time.UTC) }).WithModel(model, count, 3)
	for name, content := range notes {
		if err := aimee.Take(noor, read(name, content)); err != nil {
			t.Fatal(err)
		}
	}
	return aimee, model, count
}

func names(notes []core.Note) []string {
	var all []string
	for _, note := range notes {
		all = append(all, note.Name)
	}
	return all
}

func TestOnlyProvenAnswers(t *testing.T) {
	for _, c := range []struct {
		what   string
		answer string
		claims []core.Claim
		known  bool
	}{
		{"a quote from the note", "Vera has it.", []core.Claim{{1, "the key is with Vera"}}, true},
		{"no source", "Vera has it.", nil, false},
		{"a note that was not given", "Vera has it.", []core.Claim{{2, "The key is with Vera."}}, false},
		{"number 0", "Vera has it.", []core.Claim{{0, "The key is with Vera."}}, false},
		{"a quote that is not there", "Otto has it.", []core.Claim{{1, "The key is with Otto."}}, false},
		{"an empty quote", "Vera has it.", []core.Claim{{1, "..."}}, false},
		{"one of two", "Vera has it.", []core.Claim{{7, "x"}, {1, "key is with"}}, true},
		{"unknown, with a source", "I don't know.", []core.Claim{{1, "Vera"}}, false},
	} {
		aimee, model, _ := asking(t, map[string]string{"key.txt": door, "x.txt": "Nothing"})
		model.Draft = core.Draft{Answer: c.answer, Sources: c.claims}
		reply, err := aimee.Ask(t.Context(), noor, "Who has the key?")
		if err != nil || reply.Known != c.known || (len(reply.Sources) == 1) != c.known || !slices.Equal(names(reply.Given), []string{"key.txt"}) {
			t.Errorf("%s: %+v, %v", c.what, reply, err)
		}
		if !c.known && reply.Answer != "I don't know" {
			t.Errorf("%s: an answer without proof gets through: %q", c.what, reply.Answer)
		}
	}
}

func TestAtMostFiveNotes(t *testing.T) {
	notes := map[string]string{"x.txt": "Nothing"}
	for i := range 9 {
		notes[fmt.Sprintf("2026-07-0%d-key.txt", i+1)] = door
	}
	aimee, model, _ := asking(t, notes)
	model.Wish = "key since:2026-07"
	if _, err := aimee.Ask(t.Context(), noor, "Who has the key?"); err != nil || len(model.Got) != 5 {
		t.Errorf("the model got %d notes, %v", len(model.Got), err)
	}
}

// The page shows early what Fitting finds. Without a date in the question, the model gets the same notes.
func TestFittingFindsWhatTheModelGets(t *testing.T) {
	notes := map[string]string{"x.txt": "Nothing"}
	for i := range 9 {
		notes[fmt.Sprintf("2026-07-0%d-key.txt", i+1)] = door
	}
	aimee, model, _ := asking(t, notes)
	hits, err := aimee.Fitting(t.Context(), noor, "Who has the key?")
	if err != nil || len(hits) != 5 || model.Asked != 0 {
		t.Fatalf("%d notes, the model was asked %d times, %v", len(hits), model.Asked, err)
	}
	if _, err := aimee.Ask(t.Context(), noor, "Who has the key?"); err != nil {
		t.Fatal(err)
	}
	for i, note := range model.Got {
		if hits[i].Source != note.Name {
			t.Errorf("place %d: the page shows %s, the model got %s", i+1, hits[i].Source, note.Name)
		}
	}
}

func TestTheModelSearchesByDate(t *testing.T) {
	notes := map[string]string{"2026-05-01-key.txt": door, "2026-07-01-key.txt": door, "2026-07-02-pool.txt": "Pool\n\nClosed.", "x.txt": "Nothing"}
	for _, c := range []struct{ wish, query, first string }{
		{"key since:2026-07", "key since:2026-07", "2026-07-01-key.txt"},
		{"pool since:2026-07", "pool since:2026-07", "2026-07-02-pool.txt"},
		{"", "", "2026-05-01-key.txt"},
		{"pool", "", "2026-05-01-key.txt"},           // no date, so nothing that the question itself does not find
		{"key since:July", "", "2026-05-01-key.txt"}, // the parser refuses it
		{"DROP TABLE documents (", "", "2026-05-01-key.txt"},
	} {
		aimee, model, _ := asking(t, notes)
		model.Wish = c.wish
		reply, err := aimee.Ask(t.Context(), noor, "Who has the key?")
		if err != nil || reply.Query != c.query || model.Got[0].Name != c.first {
			t.Errorf("%q: searched for %q, got %v, %v", c.wish, reply.Query, names(model.Got), err)
		}
	}
}

func TestTheRightPartOfALongNote(t *testing.T) {
	aimee, model, _ := asking(t, map[string]string{"long.txt": "Minutes\n\n" + strings.Repeat("Nothing new.\n", 900) + "The key is with Vera.\n" + strings.Repeat("Nothing new.\n", 900), "x.txt": "Nothing"})
	if _, err := aimee.Ask(t.Context(), noor, "Who has the key?"); err != nil {
		t.Fatal(err)
	}
	if text := model.Got[0].Text; len(text) != 2000 || !strings.Contains(text, "with Vera") {
		t.Errorf("%d characters, the place found is missing or there is too much", len(text))
	}
}

func TestWithoutTheModelTheNotesRemain(t *testing.T) {
	aimee, model, count := asking(t, map[string]string{"key.txt": door, "x.txt": "Nothing"})
	model.Down = true
	reply, err := aimee.Ask(t.Context(), noor, "Who has the key?")
	if !errors.Is(err, core.ErrNoModel) || reply.Known || !slices.Equal(names(reply.Given), []string{"key.txt"}) {
		t.Errorf("%+v, %v", reply, err)
	}
	if *count != (tally{asked: 1}) {
		t.Errorf("%+v", *count)
	}
}

func TestTheLimitHolds(t *testing.T) {
	aimee, model, count := asking(t, map[string]string{"key.txt": door, "x.txt": "Nothing"})
	model.Draft = core.Draft{Answer: "Vera.", Sources: []core.Claim{{1, "Vera"}}}
	for range 3 {
		if _, err := aimee.Ask(t.Context(), noor, "Who has the key?"); err != nil {
			t.Fatal(err)
		}
	}
	reply, err := aimee.Ask(t.Context(), noor, "Who has the key?")
	if !errors.Is(err, core.ErrEnough) || model.Asked != 3 || len(reply.Given) != 1 {
		t.Errorf("asked %d times, %+v, %v", model.Asked, reply, err)
	}
	if want := (tally{3, 3, 0, 450, 45}); *count != want {
		t.Errorf("counted %+v, want %+v", *count, want)
	}
}

func TestNobodyGetsAnswersFromSomebodyElsesNotes(t *testing.T) {
	aimee, model, _ := asking(t, map[string]string{"key.txt": door})
	model.Wish = "key since:2020"
	model.Draft = core.Draft{Answer: "Vera.", Sources: []core.Claim{{1, "Vera"}}}
	reply, err := aimee.Ask(t.Context(), noor+1, "Who has the key?")
	if err != nil || reply.Known || len(reply.Given) != 0 || model.Asked != 0 {
		t.Errorf("%+v, %v, asked %d times", reply, err, model.Asked)
	}
}
