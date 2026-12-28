// The mistake of late.c in Rust. The compiler refuses it.
fn main() {
    let title = String::from("Terrace boards");
    drop(title);

    let code = String::from("bike lock 7391");
    println!("Title: {title}");
    drop(code);
}
