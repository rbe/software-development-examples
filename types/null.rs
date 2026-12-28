// The latest note of a list that may be empty. Must not compile.
struct Note {
    title: String,
}

fn latest(notes: &[Note]) -> Option<&Note> {
    notes.last()
}

fn main() {
    let notes = [Note { title: "Bins".to_string() }];
    println!("{}", latest(&notes).title);
}
