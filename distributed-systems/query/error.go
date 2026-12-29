package query

import (
	"fmt"
	"strings"
)

// Error says what is wrong with a query, and where.
type Error struct {
	Position int // counted in characters, from 1
	Message  string
}

func (e *Error) Error() string {
	return fmt.Sprintf("character %d: %s", e.Position, e.Message)
}

// Explain shows the query again, with a mark below the place of the mistake.
func (e *Error) Explain(text string) string {
	mark := strings.Repeat(" ", e.Position-1) + "^"
	return text + "\n" + mark + "\n" + e.Error()
}
