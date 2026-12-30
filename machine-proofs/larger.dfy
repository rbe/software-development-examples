// The first promise: what must be true of the result, whatever a and b are.
method Larger(a: int, b: int) returns (result: int)
  ensures result >= a && result >= b
  ensures result == a || result == b
{
  if a > b {
    result := a;
  } else {
    result := b;
  }
}
