package query

import "fmt"

type parser struct {
	tokens []token
	next   int
}

// Parse turns a query into its syntax tree. Its error is an *Error.
func Parse(text string) (Node, error) {
	found, err := tokens(text)
	if err != nil {
		return nil, err
	}
	p := &parser{tokens: found}
	node, err := p.query()
	if err != nil {
		return nil, err
	}
	if t := p.peek(); t.kind != end {
		return nil, &Error{t.position, fmt.Sprintf("%q does not fit here", t.text)}
	}
	return node, nil
}

func (p *parser) peek() token {
	return p.tokens[p.next]
}

func (p *parser) take() token {
	t := p.tokens[p.next]
	p.next++
	return t
}

// query = all { "or" all }
func (p *parser) query() (Node, error) {
	left, err := p.all()
	if err != nil {
		return nil, err
	}
	for p.peek().kind == or {
		p.take()
		right, err := p.all()
		if err != nil {
			return nil, err
		}
		left = Or{left, right}
	}
	return left, nil
}

// all = part { [ "and" ] part }
func (p *parser) all() (Node, error) {
	left, err := p.part()
	if err != nil {
		return nil, err
	}
	for {
		switch p.peek().kind {
		case and:
			p.take()
		case or, shut, end:
			return left, nil
		}
		right, err := p.part()
		if err != nil {
			return nil, err
		}
		left = And{left, right}
	}
}

// part = "not" part | single
func (p *parser) part() (Node, error) {
	if p.peek().kind != not {
		return p.single()
	}
	p.take()
	inner, err := p.part()
	if err != nil {
		return nil, err
	}
	return Not{inner}, nil
}

// single = WORD | "since:" DATE | "before:" DATE | "(" query ")"
func (p *parser) single() (Node, error) {
	t := p.peek()
	switch t.kind {
	case word:
		p.take()
		return Word{t.text}, nil
	case since:
		p.take()
		return Since{t.text}, nil
	case before:
		p.take()
		return Before{t.text}, nil
	case open:
		p.take()
		node, err := p.query()
		if err != nil {
			return nil, err
		}
		if p.peek().kind != shut {
			return nil, &Error{t.position, "this \"(\" is never closed"}
		}
		p.take()
		return node, nil
	case end:
		return nil, &Error{t.position, "expected a word or a date, but the query ends here"}
	}
	return nil, &Error{t.position, fmt.Sprintf("expected a word or a date, found %q", t.text)}
}
