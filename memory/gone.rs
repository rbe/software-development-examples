// The mistake of gone.c in Rust. The compiler refuses it.
fn best_price() -> &i32 {
    let best = 19;
    &best
}

fn main() {
    println!("Best price: {}", best_price());
}
