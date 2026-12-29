// Finds the notes with a word: careful aimee.db terrace
use rusqlite::Connection;
use std::env;

fn main() -> rusqlite::Result<()> {
    let arguments: Vec<String> = env::args().collect();
    let [_, database, word] = arguments.as_slice() else {
        panic!("Usage: careful DATABASE WORD");
    };
    let connection = Connection::open(database)?;
    let mut statement = connection.prepare(
        "SELECT name, count FROM words JOIN documents ON id = document_id WHERE word = ?1 ORDER BY name",
    )?;
    let mut rows = statement.query([word])?;
    while let Some(row) = rows.next()? {
        let (name, count): (String, i64) = (row.get(0)?, row.get(1)?);
        println!("{name} {count}");
    }
    Ok(())
}
