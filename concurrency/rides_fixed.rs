// Two doors, one number, and the lock that holds the number.
use std::sync::Mutex;
use std::thread;

fn main() {
    let rides = Mutex::new(0);
    let door = || {
        for _ in 0..1_000_000 {
            *rides.lock().unwrap() += 1;
        }
    };
    thread::scope(|doors| {
        doors.spawn(door);
        doors.spawn(door);
    });
    println!("{} of 2000000", rides.lock().unwrap());
}
