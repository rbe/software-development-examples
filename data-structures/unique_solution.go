// One solution of the exercise, part E.
package main

// unique returns every word once, in the order in which the words first occur.
func unique(words []string) []string {
	seen := map[string]bool{}
	var result []string
	for _, word := range words {
		if !seen[word] {
			seen[word] = true
			result = append(result, word)
		}
	}
	return result
}
