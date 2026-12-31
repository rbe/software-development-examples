// One solution of the exercise, part E.
package main

// regularsFast returns all names that occur at least three times, in the order of their first visit.
func regularsFast(visits []string) []string {
	counts := map[string]int{}
	var names []string
	for _, name := range visits {
		counts[name]++
		if counts[name] == 1 {
			names = append(names, name)
		}
	}
	var result []string
	for _, name := range names {
		if counts[name] >= 3 {
			result = append(result, name)
		}
	}
	return result
}
