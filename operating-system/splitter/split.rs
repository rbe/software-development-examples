// Reads text from standard input and prints one normalized word per line.
use std::io;

fn normalize(part: &str) -> String {
    let word = part.trim_matches(|c: char| !c.is_alphanumeric());
    word.to_lowercase().replace('ß', "ss")
}

fn main() -> io::Result<()> {
    let text = io::read_to_string(io::stdin())?;
    for part in text.split_whitespace() {
        let word = normalize(part);
        if !word.is_empty() {
            println!("{word}");
        }
    }
    Ok(())
}
