use std::collections::HashMap;

fn count(names: &[&str]) -> HashMap<String, i32> {
    let mut counts = HashMap::new();
    for name in names {
        *counts.entry(name.to_string()).or_insert(0) += 1;
    }
    counts
}

fn main() {
    let orders = ["tea", "coffee", "tea", "tea"];
    let counts = count(&orders);
    for name in ["tea", "coffee", "juice"] {
        match counts.get(name) {
            Some(number) => println!("{name} {number}"),
            None => println!("{name} 0"),
        }
    }
}
