// Delivers the same change several times: ./deliver TIMES
use std::env;
use std::io::{self, Read, Write};
use std::net::TcpStream;

const CHANGE: &str = r#"{"id":{"time":1,"device":"kiosk"},"name":"2026-10-02-bellows.txt",
    "version":{"kiosk":1},"text":"Bellows\n\nThe left one hisses.\n"}"#;

fn deliver(key: &str) -> io::Result<String> {
    let mut line = TcpStream::connect("127.0.0.1:8070")?;
    write!(
        line,
        "PUT /changes/2026-10-02-bellows.txt HTTP/1.1\r\nHost: 127.0.0.1:8070\r\n\
         Authorization: Bearer {key}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{CHANGE}",
        CHANGE.len()
    )?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    Ok(answer.lines().last().unwrap_or_default().to_string())
}

fn main() -> io::Result<()> {
    let times = env::args().nth(1).and_then(|n| n.parse().ok()).unwrap_or(2);
    let key = env::var("AIMEE_SYNC_KEY").unwrap_or_default();
    for number in 1..=times {
        println!("{number}: {}", deliver(&key)?);
    }
    Ok(())
}
