// Exercise, part C: puzzle B in Rust. Write the mistake of puzzle_b.c.
fn main() {
    let prices = vec![35, 240];
    // Here the list gets its second name, offer, and the offer changes to 200.
    println!("Second price: {}", prices[1]);
    // Here both names give the list back.
}
