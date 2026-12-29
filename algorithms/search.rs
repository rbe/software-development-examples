// The same two searches as in search.py.
use std::hint::black_box;
use std::time::Instant;

fn linear(numbers: &[i64], wanted: i64) -> Option<usize> {
    for (place, number) in numbers.iter().enumerate() {
        if *number == wanted {
            return Some(place);
        }
    }
    None
}

fn binary(numbers: &[i64], wanted: i64) -> Option<usize> {
    let mut low = 0;
    let mut high = numbers.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if numbers[middle] < wanted {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    if numbers.get(low) == Some(&wanted) { Some(low) } else { None }
}

// Prints the middle one of five runs, in milliseconds.
fn measure(name: &str, search: fn(&[i64], i64) -> Option<usize>, numbers: &[i64]) {
    let last = numbers.len() - 1;
    let mut times = Vec::new();
    for _ in 0..5 {
        let start = Instant::now();
        // black_box keeps the compiler from working out the answer in advance.
        let place = search(black_box(numbers), black_box(numbers[last]));
        times.push(start.elapsed());
        assert_eq!(place, Some(last));
    }
    times.sort();
    println!("{} {name} {:.4} ms", numbers.len(), times[2].as_secs_f64() * 1000.0);
}

fn main() {
    for size in [1000, 1_000_000] {
        let numbers: Vec<i64> = (0..size).map(|place| 2 * place).collect();
        measure("linear", linear, &numbers);
        measure("binary", binary, &numbers);
    }
}
