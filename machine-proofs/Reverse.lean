-- A list turned around, and a proof that turning it twice changes nothing.
def turn : List Nat → List Nat
  | [] => []
  | first :: rest => turn rest ++ [first]

theorem turn_append (a : List Nat) (x : Nat) : turn (a ++ [x]) = x :: turn a := by
  induction a with
  | nil => rfl
  | cons first rest known => simp [turn, known]

theorem turn_twice (a : List Nat) : turn (turn a) = a := by
  induction a with
  | nil => rfl
  | cons first rest known => simp [turn, turn_append, known]

#eval turn [2, 1, 4]
