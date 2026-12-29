// The poster in Rust. The call at the end is wrong on purpose.
struct Date {
    year: u16,
    month: u8,
    day: u8,
}

fn poster(title: &str, day: Date) {
    println!("{}", title.to_uppercase());
    println!("When: {}-{:02}-{:02}", day.year, day.month, day.day);
}

fn main() {
    let day = Date { year: 2026, month: 7, day: 18 };
    poster(day, "Summer party");
}
