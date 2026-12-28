fn count(words: &[&str], wanted: &str) -> usize {
    words.iter().filter(|word| **word == wanted).count()
}

fn main() {
    let words = ["key", "cellar", "key"];
    println!("key: {}", count(&words, "key"));
}
