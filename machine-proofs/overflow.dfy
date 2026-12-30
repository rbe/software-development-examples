// Numbers as in Java, Go's int32 and Rust's i32: they end at about two billion.
newtype int32 = n: int | -0x8000_0000 <= n < 0x8000_0000

method Middle(low: int32, high: int32) returns (middle: int32)
  requires 0 <= low < high
  ensures low <= middle < high
{
  middle := low + (high - low) / 2;
}
