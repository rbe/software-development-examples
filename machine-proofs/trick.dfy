// This "proof" is accepted, and it is worth nothing. Never let an "assume" pass a review.
method Lottery() returns (number: int)
  ensures number == 42 && number == 43
{
  assume {:axiom} false;
  number := 7;
}
