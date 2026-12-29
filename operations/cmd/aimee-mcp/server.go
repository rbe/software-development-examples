package main

import (
	"context"
	"errors"
	"io/fs"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"example.org/aimee/core"
)

const most = 10 // hits, because every one costs the model context

// notes is all that the tools get to see of the core. Methods that change something are not in it.
type notes interface {
	Search(ctx context.Context, owner core.Owner, by, text string) ([]core.Hit, error)
	Get(owner core.Owner, name string) (core.Note, error)
}

type question struct {
	Query string `json:"query" jsonschema:"one or two words that must be in the note, such as: terrace winter. Also: or, not, since:2026-05"`
}

type answer struct {
	Hits []hit `json:"hits"`
}

type hit struct {
	Name    string `json:"name"`
	Title   string `json:"title"`
	Excerpt string `json:"excerpt"`
}

type request struct {
	Name string `json:"name" jsonschema:"the name of a note, exactly as search returns it"`
}

type note struct {
	Title string `json:"title"`
	Text  string `json:"text"`
}

// newServer offers the notes of one owner. No tool takes an owner, so no model can choose one.
func newServer(aimee notes, owner core.Owner) *mcp.Server {
	server := mcp.NewServer(&mcp.Implementation{Name: "aimee", Version: "1"}, nil)
	readOnly := &mcp.ToolAnnotations{ReadOnlyHint: true}

	mcp.AddTool(server, &mcp.Tool{
		Name: "search", Annotations: readOnly,
		Description: "Finds the user's own notes that contain all the given words, best first.",
	}, func(ctx context.Context, _ *mcp.CallToolRequest, in question) (*mcp.CallToolResult, answer, error) {
		found, err := aimee.Search(ctx, owner, "best", in.Query)
		if err != nil {
			return nil, answer{}, err
		}
		out := answer{Hits: []hit{}}
		for _, h := range found[:min(len(found), most)] {
			out.Hits = append(out.Hits, hit{h.Source, h.Title, h.Excerpt})
		}
		return nil, out, nil
	})

	mcp.AddTool(server, &mcp.Tool{
		Name: "read_note", Annotations: readOnly,
		Description: "Returns the full text of one of the user's notes.",
	}, func(_ context.Context, _ *mcp.CallToolRequest, in request) (*mcp.CallToolResult, note, error) {
		found, err := aimee.Get(owner, in.Name)
		if errors.Is(err, fs.ErrNotExist) {
			return nil, note{}, errors.New("there is no note with this name")
		}
		return nil, note{found.Title, found.Text}, err
	})
	return server
}
