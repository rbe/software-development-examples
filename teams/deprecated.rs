struct Stop {
    east: i32,
    north: i32,
}

fn distance_in_meters(a: &Stop, b: &Stop) -> i32 {
    (a.east - b.east).abs() + (a.north - b.north).abs()
}

#[deprecated(note = "use distance_in_meters")]
fn distance(a: &Stop, b: &Stop) -> f64 {
    f64::from(distance_in_meters(a, b)) / 1000.0
}

fn main() {
    let kitchen = Stop { east: 0, north: 0 };
    let garden = Stop { east: 500, north: 0 };
    println!("{} km", distance(&kitchen, &garden));
}
