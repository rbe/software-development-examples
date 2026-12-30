-------------------------------- MODULE Lock --------------------------------
\* Two workers and one door. Each looks whether the door is free, then goes in.
VARIABLES busy, at
vars == <<busy, at>>
Workers == {"cook", "waiter"}

Init == busy = FALSE /\ at = [w \in Workers |-> "outside"]

Look(w) == /\ at[w] = "outside"
           /\ busy = FALSE
           /\ at' = [at EXCEPT ![w] = "saw it free"]
           /\ UNCHANGED busy

Enter(w) == /\ at[w] = "saw it free"
            /\ busy' = TRUE
            /\ at' = [at EXCEPT ![w] = "inside"]

Leave(w) == /\ at[w] = "inside"
            /\ busy' = FALSE
            /\ at' = [at EXCEPT ![w] = "outside"]

Next == \E w \in Workers : Look(w) \/ Enter(w) \/ Leave(w)
Spec == Init /\ [][Next]_vars

OnlyOne == ~(at["cook"] = "inside" /\ at["waiter"] = "inside")
=============================================================================
