// Proved, and still wrong: the shares add up to the bill.
include "sum.dfy"

method Split(cents: nat, people: nat) returns (shares: seq<nat>)
  requires people > 0
  ensures |shares| == people
  ensures Sum(shares) == cents
{
  shares := [cents];
  while |shares| < people
    invariant |shares| <= people
    invariant Sum(shares) == cents
  {
    shares := shares + [0];
  }
}

method Main() {
  var shares := Split(10_000, 3);
  print shares, "\n";
}
