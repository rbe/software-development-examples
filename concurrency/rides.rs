// The same two doors in Rust. The compiler refuses this program.
use std::thread;

fn door(rides: &mut u32) {
    for _ in 0..1_000_000 {
        *rides += 1;
    }
}

fn main() {
    let mut rides = 0;
    thread::scope(|doors| {
        doors.spawn(|| door(&mut rides));
        doors.spawn(|| door(&mut rides));
    });
    println!("{rides} of 2000000");
}
