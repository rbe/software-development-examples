// Faulty on purpose: what is the newest of no notes?
fn newest<'a>(names: &[&'a str]) -> &'a str {
    names[names.len() - 1]
}

fn main() {
    println!("{}", newest(&["2026-05-14-beer-garden.txt", "2026-08-30-bins.txt"]));
    println!("{}", newest(&[]));
}
