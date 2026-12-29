// One function for every type whose values can be ordered.
fn largest<T: Ord>(items: &[T]) -> Option<&T> {
    let mut best = items.first()?;
    for item in items {
        if item > best {
            best = item;
        }
    }
    Some(best)
}

fn main() {
    println!("{:?}", largest(&[35, 240, 19]));
    println!("{:?}", largest(&["bins", "terrace", "hedge"]));
}
