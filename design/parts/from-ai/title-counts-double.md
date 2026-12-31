# Search: double the score when a wanted word is in the title

## What changes

Only `score` in `search/search.go` changes. After the TF-IDF sum is computed, the sum is doubled if at least one of the wanted words is in the title of the hit. `hasOne` already does this check for an excerpt line, so it is reused for the title.

```go
// score adds up TF-IDF: the share of each word in the document, times the rarity of the word.
// A hit whose title has one of the words counts double.
func score(match store.Match, matches store.Matches, words []string) float64 {
	sum := 0.0
	for _, word := range words {
		if share := match.Shares[word]; share > 0 {
			sum += share * math.Log(float64(matches.Documents)/float64(matches.With[word]))
		}
	}
	if hasOne(match.Title, words) {
		sum *= 2
	}
	return sum
}
```

Nothing else changes. `rank` already passes `match` (which carries `Title` through the embedded `store.Note`) to `score`, and the sort in `rank` still orders by score, then by source name.

## Notes

- "Counts double" is read as doubling the whole score of the hit, not only the TF-IDF part of one word. Since the whole sum is doubled, the rule holds even when several words match.
- If no wanted word has a share in the document, the sum is 0 and doubling leaves it at 0.
- `query.Split` is used by `hasOne` for the excerpt. The title is split the same way, so a title word matches a wanted word exactly as an excerpt word does. I did not read the `query` package, so I have not checked how `Split` normalizes case or punctuation.
- `store.Note.Title` is documented as the title. The `store` documentation does not say whether `Matches` fills `Title` for every match, so this assumes it does, as `rank` already does.
- No test was run. I read only the two files you named.
