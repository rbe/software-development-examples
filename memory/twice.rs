// The mistake of twice.c in Rust. The compiler refuses it.
fn show(title: String) {
    println!("Title: {title}");
}

fn main() {
    let title = String::from("Terrace boards");
    show(title);
    drop(title);
}
