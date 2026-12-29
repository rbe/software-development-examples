package main

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"example.org/aimee/core"
	"example.org/aimee/store/memory"
)

const noor, ben = core.Owner(1), core.Owner(2)

// connect gives a client of an assistant that works for this owner.
func connect(t *testing.T, aimee *core.Aimee, owner core.Owner) *mcp.ClientSession {
	t.Helper()
	here, there := mcp.NewInMemoryTransports()
	if _, err := newServer(aimee, owner).Connect(t.Context(), here, nil); err != nil {
		t.Fatal(err)
	}
	session, err := mcp.NewClient(&mcp.Implementation{Name: "test", Version: "1"}, nil).Connect(t.Context(), there, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { session.Close() })
	return session
}

// call returns the answer as text, and whether it is an error.
func call(t *testing.T, session *mcp.ClientSession, tool string, arguments map[string]any) (string, bool) {
	t.Helper()
	result, err := session.CallTool(context.Background(), &mcp.CallToolParams{Name: tool, Arguments: arguments})
	if err != nil {
		return err.Error(), true
	}
	text, err := json.Marshal(result.Content)
	if err != nil {
		t.Fatal(err)
	}
	return string(text), result.IsError
}

func start(t *testing.T) *core.Aimee {
	t.Helper()
	store := memory.New()
	clock := func() time.Time { return time.Date(2026, 6, 1, 0, 0, 0, 0, time.UTC) }
	aimee := core.New(core.Ways{"best": core.Best(store)}, store, clock)
	if _, err := aimee.Add(noor, "Ladder", "In the shed, behind the bicycle."); err != nil {
		t.Fatal(err)
	}
	return aimee
}

func TestAnAssistantSearchesAndReads(t *testing.T) {
	session := connect(t, start(t), noor)
	if text, failed := call(t, session, "search", map[string]any{"query": "shed"}); failed || !strings.Contains(text, "2026-06-01-ladder.txt") {
		t.Errorf("search: %s", text)
	}
	if text, failed := call(t, session, "read_note", map[string]any{"name": "2026-06-01-ladder.txt"}); failed || !strings.Contains(text, "behind the bicycle") {
		t.Errorf("read_note: %s", text)
	}
	if text, failed := call(t, session, "search", map[string]any{"query": "shed ("}); !failed || !strings.Contains(text, "character 7") {
		t.Errorf("a mistake in the query: %s", text)
	}
}

// The assistant of Ben gets the same answer for a note of Noor as for none.
func TestAnAssistantSeesOnlyItsOwner(t *testing.T) {
	session := connect(t, start(t), ben)
	if text, _ := call(t, session, "search", map[string]any{"query": "shed"}); strings.Contains(text, "ladder") {
		t.Errorf("search: %s", text)
	}
	theirs, failed1 := call(t, session, "read_note", map[string]any{"name": "2026-06-01-ladder.txt"})
	none, failed2 := call(t, session, "read_note", map[string]any{"name": "nothing.txt"})
	if !failed1 || !failed2 || theirs != none {
		t.Errorf("got %s and %s", theirs, none)
	}
	if text, failed := call(t, session, "search", map[string]any{"query": "shed", "owner": 1}); !failed {
		t.Errorf("a model chose the owner: %s", text)
	}
}

// A new tool is a new door. Whoever adds one has to come by here, and by docs/threats.md.
func TestTheToolsAreReadOnly(t *testing.T) {
	list, err := connect(t, start(t), noor).ListTools(t.Context(), nil)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, tool := range list.Tools {
		names = append(names, tool.Name)
	}
	if got := strings.Join(names, " "); got != "read_note search" {
		t.Errorf("tools: %s", got)
	}
}
