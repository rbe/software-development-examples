// Two types share a behavior through a trait.
struct Note {
    title: String,
    date: String,
}

struct Document {
    title: String,
}

trait Label {
    fn label(&self) -> String;
}

impl Label for Note {
    fn label(&self) -> String {
        format!("{} ({})", self.title, self.date)
    }
}

impl Label for Document {
    fn label(&self) -> String {
        self.title.clone()
    }
}

fn print_label<T: Label>(item: &T) {
    println!("[ {} ]", item.label());
}

fn main() {
    print_label(&Note { title: "Bins".to_string(), date: "2026-08-30".to_string() });
    print_label(&Document { title: "Lease".to_string() });
}
