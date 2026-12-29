// Reads an answer of aimeed from standard input and shows the hits.
use serde::Deserialize;
use std::io;

#[derive(Deserialize)]
struct Answer {
    hits: Vec<Hit>,
}

#[derive(Deserialize)]
struct Hit {
    source: String,
    title: String,
    score: f64,
}

fn main() -> Result<(), serde_json::Error> {
    let answer: Answer = serde_json::from_reader(io::stdin())?;
    for hit in answer.hits {
        println!("{:.3} {} ({})", hit.score, hit.title, hit.source);
    }
    Ok(())
}
