// This must not compile: the call needs an unsafe block.
/// # Safety
/// `start` must point to at least one byte.
unsafe fn first_byte(start: *const u8) -> u8 {
    unsafe { *start }
}

fn main() {
    let word = "ladder";
    println!("{}", first_byte(word.as_ptr()));
}
