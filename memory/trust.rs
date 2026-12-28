// FAULTY on purpose: in the unsafe block, nobody asks whether the place exists.
#[repr(C)]
struct Entry {
    word: [u8; 16],
    count: i32,
}

fn main() {
    let word = std::env::args().nth(1).expect("say a word");
    let mut entry = Entry { word: [0; 16], count: 3 };

    let start = entry.word.as_mut_ptr();
    let mut i = 0;
    for letter in word.bytes() {
        unsafe { *start.add(i) = letter }
        i += 1;
    }
    println!("{word}: {} times", entry.count);
}
