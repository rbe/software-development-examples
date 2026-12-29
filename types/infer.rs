// The compiler works out the type of the list. Faulty on purpose.
fn main() {
    let mut words = Vec::new();
    words.push("terrace");
    words.push(14);
    println!("{words:?}");
}
