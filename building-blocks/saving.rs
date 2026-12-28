// How many months until the telescope is paid for?
use std::io::{self, Write};

fn main() -> io::Result<()> {
    print!("Price: ");
    io::stdout().flush()?;
    let mut line = String::new();
    io::stdin().read_line(&mut line)?;
    let price: i32 = line.trim().parse().expect("not a whole number");

    print!("Saved per month: ");
    io::stdout().flush()?;
    let mut line = String::new();
    io::stdin().read_line(&mut line)?;
    let monthly: i32 = line.trim().parse().expect("not a whole number");

    // Without this check, the loop below may never end.
    if monthly <= 0 {
        eprintln!("That way it takes forever.");
        std::process::exit(1);
    }

    let mut months = 0;
    let mut saved = 0;
    while saved < price {
        saved += monthly;
        months += 1;
    }

    println!("Months: {months}");
    Ok(())
}
