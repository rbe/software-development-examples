fn main() {
    let word = std::env::args().nth(1).expect("say how many days");
    let days: i32 = word.parse().expect("not a whole number");

    match days.checked_mul(24 * 60 * 60 * 1000) {
        Some(milliseconds) => println!("{days} days = {milliseconds} milliseconds"),
        None => println!("{days} days are too many for this program."),
    }
}
