pub fn late_fee(days: i32) -> i32 {
    if days <= 14 {
        return 0;
    }
    ((days - 14) * 50).min(500)
}

#[test]
fn late_fee_at_the_borders() {
    let cases = [(0, 0), (14, 0), (15, 50), (23, 450), (24, 500), (25, 500)];
    for (days, expected) in cases {
        assert_eq!(late_fee(days), expected, "after {days} days");
    }
}
