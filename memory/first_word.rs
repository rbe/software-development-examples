// A borrowed word that outlives its note. The compiler refuses it.
fn first_word(text: &str) -> &str {
    text.split_whitespace().next().unwrap_or("")
}

fn main() {
    let first;
    {
        let note = String::from("Terrace boards");
        first = first_word(&note);
    }
    println!("{first}");
}
