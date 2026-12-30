// The same with the sentence that was missing: no two shares differ by more than one cent.
include "sum.dfy"

method Split(cents: nat, people: nat) returns (shares: seq<nat>)
  requires people > 0
  ensures |shares| == people
  ensures Sum(shares) == cents
  ensures forall i, j :: 0 <= i < people && 0 <= j < people ==>
    shares[i] <= shares[j] + 1
{
  var low := cents / people;
  var extra := cents % people; // so many people pay one cent more
  shares := [];
  while |shares| < people
    invariant |shares| <= people
    invariant forall i :: 0 <= i < |shares| ==> low <= shares[i] <= low + 1
    invariant Sum(shares) == |shares| * low + Smaller(|shares|, extra)
  {
    var share := if |shares| < extra then low + 1 else low;
    shares := shares + [share];
  }
}

function Smaller(a: nat, b: nat): nat {
  if a < b then a else b
}

method Main() {
  var shares := Split(10_000, 3);
  print shares, "\n";
}
