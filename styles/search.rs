// The small search in Rust: a struct with a method, and a chain of functions.
use std::{env, fs, io};

struct Entry {
    name: String,
    words: Vec<String>,
}

impl Entry {
    fn count(&self, wanted: &[String]) -> usize {
        let count = |word| self.words.iter().filter(|found| *found == word).count();
        if wanted.iter().any(|word| count(word) == 0) {
            return 0;
        }
        wanted.iter().map(count).sum()
    }
}

fn split(text: &str) -> Vec<String> {
    text.to_lowercase()
        .split_whitespace()
        .map(|part| part.trim_matches(|char: char| !char.is_alphanumeric()))
        .filter(|word| !word.is_empty())
        .map(String::from)
        .collect()
}

fn search<'a>(entries: &'a [Entry], wanted: &[String]) -> Vec<(usize, &'a str)> {
    let mut hits: Vec<_> = entries
        .iter()
        .map(|entry| (entry.count(wanted), entry.name.as_str()))
        .filter(|(count, _)| *count > 0)
        .collect();
    hits.sort_by_key(|(count, name)| (usize::MAX - count, *name));
    hits
}

fn main() -> io::Result<()> {
    let mut entries = Vec::new();
    for file in fs::read_dir("collection")? {
        let path = file?.path();
        if path.extension().is_some_and(|end| end == "txt" || end == "md") {
            let name = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
            entries.push(Entry { name, words: split(&fs::read_to_string(&path)?) });
        }
    }
    let wanted = split(&env::args().skip(1).collect::<Vec<_>>().join(" "));
    for (count, name) in search(&entries, &wanted) {
        println!("{count} {name}");
    }
    Ok(())
}
