// An entry is a note or a document, and a match answers for both.
enum Entry {
    Note { title: String, date: String },
    Document { title: String },
}

fn line(entry: &Entry) -> String {
    match entry {
        Entry::Note { title, date } => format!("{date}: {title}"),
        Entry::Document { title } => format!("document: {title}"),
    }
}

fn main() {
    let bins = Entry::Note { title: "Bins".to_string(), date: "2026-08-30".to_string() };
    let lease = Entry::Document { title: "Lease".to_string() };
    println!("{}", line(&bins));
    println!("{}", line(&lease));
}
