package query

import "fmt"

// Sentence turns a question in plain words into a query for every note that has at least one of them.
// Words such as "not" mean nothing special here. Without any word, the node is nil.
func Sentence(text string) (Node, error) {
	if len([]rune(text)) > longest {
		return nil, &Error{longest + 1, fmt.Sprintf("a question may have at most %d characters", longest)}
	}
	var node Node
	seen := map[string]bool{}
	for _, word := range Split(text) {
		if seen[word] {
			continue
		}
		seen[word] = true
		if node == nil {
			node = Word{word}
		} else {
			node = Or{node, Word{word}}
		}
	}
	return node, nil
}
