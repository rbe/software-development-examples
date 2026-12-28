// The mistake of puzzle_a.c in Rust. It stops while it runs.
fn main() {
    let prices = [35, 240, 19];
    let mut sum = 0;
    for i in 0..=3 {
        sum += prices[i];
    }
    println!("Sum: {sum}");
}
