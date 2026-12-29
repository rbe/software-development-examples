// Adds up a table of numbers twice: row by row, and column by column.
use std::hint::black_box;
use std::time::Instant;

fn by_rows(grid: &[i32], width: usize) -> i64 {
    let mut sum = 0;
    for row in 0..width {
        for column in 0..width {
            sum += grid[row * width + column] as i64;
        }
    }
    sum
}

fn by_columns(grid: &[i32], width: usize) -> i64 {
    let mut sum = 0;
    for column in 0..width {
        for row in 0..width {
            sum += grid[row * width + column] as i64;
        }
    }
    sum
}

// The middle one of nine measurements, in nanoseconds per number.
fn measure(add: fn(&[i32], usize) -> i64, grid: &[i32], width: usize) -> f64 {
    let rounds = (20_000_000 / grid.len()).max(1);
    let mut times = Vec::new();
    for _ in 0..9 {
        let start = Instant::now();
        for _ in 0..rounds {
            black_box(add(black_box(grid), width));
        }
        times.push(start.elapsed().as_nanos() as f64 / (rounds * grid.len()) as f64);
    }
    times.sort_by(f64::total_cmp);
    times[4]
}

fn main() {
    println!("  width      size  by rows  by columns  (nanoseconds per number)");
    for width in [50, 500, 5_000] {
        let grid: Vec<i32> = (0..width * width).map(|number| number as i32).collect();
        assert_eq!(by_rows(&grid, width), by_columns(&grid, width));
        let size = width * width * 4 / 1000;
        let rows = measure(by_rows, &grid, width);
        let columns = measure(by_columns, &grid, width);
        println!("{width:7} {size:6} KB {rows:8.2} {columns:11.2}");
    }
}
