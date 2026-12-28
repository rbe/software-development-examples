// Prints the title of a note, cut off after 20 bytes.
struct Note {
    title: String,
}

fn show(note: &Note) {
    if note.title.len() > 20 {
        println!("{}...", &note.title[..20]);
    } else {
        println!("{}", note.title);
    }
}

fn main() {
    let title = std::env::args().nth(1).expect("a title is missing");
    show(&Note { title });
}
