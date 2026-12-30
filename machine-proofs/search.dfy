// The search from chapter "Reasoning about programs", with a proof that a machine checks.
method FirstNotSmaller(numbers: seq<int>, wanted: int) returns (low: nat)
  requires forall i, j :: 0 <= i < j < |numbers| ==> numbers[i] <= numbers[j]
  ensures low <= |numbers|
  ensures forall i :: 0 <= i < low ==> numbers[i] < wanted
  ensures forall i :: low <= i < |numbers| ==> numbers[i] >= wanted
{
  low := 0;
  var high := |numbers|;
  while low < high
    invariant low <= high <= |numbers|
    invariant forall i :: 0 <= i < low ==> numbers[i] < wanted
    invariant forall i :: high <= i < |numbers| ==> numbers[i] >= wanted
  {
    var middle := (low + high) / 2;
    if numbers[middle] < wanted {
      low := middle + 1;
    } else {
      high := middle;
    }
  }
}

method Main() {
  var tags := [203, 207, 208, 211, 212, 214, 219, 220, 226, 231];
  var place := FirstNotSmaller(tags, 219);
  print "219 is at ", place, "\n";
}
