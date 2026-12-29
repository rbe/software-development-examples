// Lend a list to read it, lend it to change it, and keep it.
fn count(drinks: &Vec<String>) -> usize {
    drinks.len()
}

fn add_milk(drinks: &mut Vec<String>) {
    drinks.push(String::from("milk"));
}

fn main() {
    let mut drinks = vec![String::from("tea")];
    add_milk(&mut drinks);
    println!("{} drinks: {drinks:?}", count(&drinks));
}
