fn shorten(text: &str, length: usize) -> String {
    if text.len() <= length {
        return text.to_string();
    }
    return format!("{}...", text.chars().take(length - 3).collect::<String>());
}

fn main() {
    println!("{}", shorten("The soup needs less salt and more time.", 16));
    println!("{}", shorten("Buy milk", 16));
    println!("{}", shorten("Café by the station", 7));
    println!("{}", shorten("Buy milk", 2));
}
