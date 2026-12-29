fn main() {
    let beds = ["beans", "peas", "roses"];
    for number in 1..=beds.len() {
        match beds.get(number) {
            Some(bed) => println!("{bed}"),
            None => println!("There is no bed {number}."),
        }
    }
}
