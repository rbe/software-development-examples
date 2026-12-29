// The mistake of grow.c in Rust. The compiler refuses it.
fn main() {
    let mut prices = vec![35, 240];

    let first = &prices[0];
    prices.push(19);
    println!("First price: {first}");
}
