fn shipping(total: i32, express: bool) -> i32 {
    let mut cost = 5;
    if total > 50 {
        cost = 0;
    }
    if express {
        cost = cost + 8;
    }
    cost
}

fn main() {
    println!("{}", shipping(50, false));
}
