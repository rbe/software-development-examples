// Print the first line of every file that is named on the command line.
use std::{env, fs, io};

fn title(path: &str) -> Result<String, io::Error> {
    let text = fs::read_to_string(path)?;
    let first = text.lines().next().unwrap_or("");
    Ok(first.trim().to_string())
}

fn main() {
    for path in env::args().skip(1) {
        match title(&path) {
            Ok(line) => println!("{line}"),
            Err(error) => eprintln!("Skipped: {path}: {error}"),
        }
    }
}
