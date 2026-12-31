// Exercise, part C: puzzle C in Rust. Write the mistake of puzzle_c.c.
fn total(prices: Vec<i32>) -> i32 {
    prices[0] + prices[1]
}

fn main() {
    let prices = vec![35, 240];
    println!("Total: {}", total(prices));
    // Here the first price is printed once more.
}
