// Is it bin day?
fn main() {
    let day = "Thursday";

    match day {
        "Thursday" => println!("Put the bins out."),
        "Saturday" | "Sunday" => println!("Nobody comes at the weekend."),
        _ => println!("Not today."),
    }
}
