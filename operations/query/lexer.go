package query

import (
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"
)

type kind int

const (
	word kind = iota
	since
	before
	and
	or
	not
	open
	shut
	end
)

type token struct {
	kind     kind
	text     string
	position int
}

var keywords = map[string]kind{"and": and, "or": or, "not": not}
var filters = map[string]kind{"since": since, "before": before}

// The parser calls itself for every parenthesis. The limit keeps that harmless.
const longest = 1000

func tokens(text string) ([]token, error) {
	characters := []rune(text)
	if len(characters) > longest {
		return nil, &Error{longest + 1, fmt.Sprintf("a query may have at most %d characters", longest)}
	}

	var found []token
	i := 0
	for i < len(characters) {
		start := i
		i++
		switch characters[start] {
		case ' ', '\t', '\n', '\r':
			// Spaces only separate.
		case '(':
			found = append(found, token{open, "(", start + 1})
		case ')':
			found = append(found, token{shut, ")", start + 1})
		default:
			for i < len(characters) && !separates(characters[i]) {
				i++
			}
			t, err := classify(string(characters[start:i]), start+1)
			if err != nil {
				return nil, err
			}
			found = append(found, t)
		}
	}
	return append(found, token{end, "", len(characters) + 1}), nil
}

// classify decides what a piece between two spaces is.
func classify(text string, position int) (token, error) {
	// Cut the left end first, or a quote in front hides the filter.
	whole := normalize(text)
	rest := strings.TrimLeftFunc(whole, func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsNumber(c)
	})
	at := position + utf8.RuneCountInString(whole) - utf8.RuneCountInString(rest)
	name, value, colon := strings.Cut(rest, ":")
	if filter, known := filters[name]; known && colon {
		if !isDate(value) {
			message := fmt.Sprintf("%q is not a date, write %s:2026-05 or %s:2026-05-14", value, name, name)
			return token{}, &Error{at + len(name) + 1, message}
		}
		return token{filter, value, position}, nil
	}
	if colon && value != "" && isName(name) {
		return token{}, &Error{at, fmt.Sprintf(`I do not know "%s:", only "since:" and "before:"`, name)}
	}

	plain := trim(whole)
	if plain == "" {
		return token{}, &Error{position, fmt.Sprintf("%q has no letter and no digit", text)}
	}
	if keyword, known := keywords[plain]; known {
		return token{keyword, plain, position}, nil
	}
	return token{word, plain, position}, nil
}
