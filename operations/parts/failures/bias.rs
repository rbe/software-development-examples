// A number that has outgrown its place: rustc --edition 2024 parts/failures/bias.rs
fn to_i16(value: f64) -> Option<i16> {
    if value >= -32768.0 && value <= 32767.0 { Some(value as i16) } else { None }
}

fn main() {
    for value in [20000.0, 40000.0] {
        println!("{value}: as gives {}, checked {:?}", value as i16, to_i16(value));
    }
}
