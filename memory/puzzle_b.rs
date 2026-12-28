// The mistake of puzzle_b.c in Rust. The compiler refuses it.
fn main() {
    let prices = vec![35, 240];
    let mut offer = prices;
    offer[1] = 200;
    println!("Second price: {}", prices[1]);
    drop(offer);
    drop(prices);
}
