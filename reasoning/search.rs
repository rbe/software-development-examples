// The same search in Rust. debug_assert! is checked in a normal build
// and left out with `rustc -O`.
fn first_not_smaller(numbers: &[i32], wanted: i32) -> usize {
    debug_assert!(numbers.is_sorted(), "before: in order");
    let mut low = 0;
    let mut high = numbers.len();
    while low < high {
        debug_assert!(numbers[..low].iter().all(|n| *n < wanted));
        debug_assert!(numbers[high..].iter().all(|n| *n >= wanted));
        let middle = low + (high - low) / 2;
        if numbers[middle] < wanted {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low
}

fn main() {
    let tags = [203, 207, 208, 211, 212, 214, 219, 220, 226, 231];
    println!("214 at {}", first_not_smaller(&tags, 214));
    println!("999 at {}", first_not_smaller(&tags, 999));
    println!("214 at {}", first_not_smaller(&[214, 203], 214));
}
