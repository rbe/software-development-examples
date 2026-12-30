// The sum of a list, as a definition: the last number and the sum of all before it.
function Sum(numbers: seq<nat>): nat {
  if numbers == [] then 0
  else Sum(numbers[..|numbers| - 1]) + numbers[|numbers| - 1]
}
