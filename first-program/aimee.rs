// Aimee, step 1: put one note into a text file.
use std::fs::OpenOptions;
use std::io::{self, Write};

fn main() -> io::Result<()> {
    println!("What should I remember?");
    print!("> ");
    io::stdout().flush()?;

    let mut line = String::new();
    io::stdin().read_line(&mut line)?;
    let note = line.trim_end();

    let mut file = OpenOptions::new()
        .append(true)
        .create(true)
        .open("notes.txt")?;
    writeln!(file, "{note}")?;

    println!("Noted: {note}");
    Ok(())
}
