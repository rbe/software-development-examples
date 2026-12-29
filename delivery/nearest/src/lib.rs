// Compares one vector with many. Go calls it, see rust.go.
use std::slice;

const LANES: usize = 16;

/// Multiplies the numbers in pairs and adds up the products.
/// A row holds four bytes for each number, just as they stand in the database.
fn dot(query: &[f32], row: &[u8]) -> f32 {
    let mut sums = [0.0f32; LANES];
    let mut numbers = query.chunks_exact(LANES);
    let mut bytes = row.chunks_exact(4 * LANES);
    for (q, b) in (&mut numbers).zip(&mut bytes) {
        for i in 0..LANES {
            sums[i] += q[i] * number(&b[4 * i..]);
        }
    }
    let rest = numbers
        .remainder()
        .iter()
        .zip(bytes.remainder().chunks_exact(4));
    sums.iter().sum::<f32>() + rest.map(|(q, b)| q * number(b)).sum::<f32>()
}

fn number(bytes: &[u8]) -> f32 {
    f32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]])
}

/// Writes one score for each of the `count` rows.
///
/// # Safety
/// `query` must point to `size` numbers, `rows` to `4 * size * count` bytes, and `scores` to
/// space for `count` numbers. Nobody else may use them during the call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nearest_scores(
    query: *const f32,
    size: usize,
    rows: *const u8,
    count: usize,
    scores: *mut f32,
) {
    // SAFETY: the caller promises that this memory exists.
    let (query, rows, scores) = unsafe {
        (
            slice::from_raw_parts(query, size),
            slice::from_raw_parts(rows, 4 * size * count),
            slice::from_raw_parts_mut(scores, count),
        )
    };
    for (score, row) in scores.iter_mut().zip(rows.chunks_exact(4 * size)) {
        *score = dot(query, row);
    }
}
