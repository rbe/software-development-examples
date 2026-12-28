// The same mistake as in neighbor.c. Rust stops at the letter that has no place.
struct Entry {
    word: [u8; 16],
    count: i32,
}

fn main() {
    let word = std::env::args().nth(1).expect("say a word");
    let mut entry = Entry { word: [0; 16], count: 3 };

    let mut i = 0;
    for letter in word.bytes() {
        entry.word[i] = letter;
        i += 1;
    }
    println!("{word}: {} times", entry.count);
}
