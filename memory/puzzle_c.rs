// The mistake of puzzle_c.c in Rust. The compiler refuses it.
fn total(prices: Vec<i32>) -> i32 {
    prices[0] + prices[1]
}

fn main() {
    let prices = vec![35, 240];
    println!("Total: {}", total(prices));
    println!("First price: {}", prices[0]);
}
