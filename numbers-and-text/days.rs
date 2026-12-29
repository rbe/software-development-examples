fn main() {
    let word = std::env::args().nth(1).expect("say how many days");
    let days: i32 = word.parse().expect("not a whole number");

    let milliseconds = days * 24 * 60 * 60 * 1000;
    println!("{days} days = {milliseconds} milliseconds");
}
