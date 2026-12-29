// The states of a document as a type: each state has exactly the data that belongs to it.
enum Document {
    New { name: String },
    Read { name: String, text: String },
    Indexed { name: String, words: usize },
    Failed { name: String, reason: String },
}

use Document::*;

fn step(document: Document) -> Document {
    match document {
        New { name } => match std::fs::read_to_string(&name) {
            Ok(text) => Read { name, text },
            Err(error) => Failed { name, reason: error.to_string() },
        },
        Read { name, text } => Indexed { name, words: text.split_whitespace().count() },
        end => end,
    }
}

fn main() {
    for name in ["states.rs", "missing.txt"] {
        match step(step(New { name: name.to_string() })) {
            Indexed { name, words } => println!("{name}: {words} words"),
            Failed { name, reason } => println!("{name}: failed, {reason}"),
            New { name } | Read { name, .. } => println!("{name}: still on its way"),
        }
    }
}
