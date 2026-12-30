------------------------------ MODULE Peterson ------------------------------
\* Peterson's lock for two: raise your flag, let the other one go first, then wait.
VARIABLES flag, turn, at
vars == <<flag, turn, at>>
Workers == {"cook", "waiter"}
Other(w) == IF w = "cook" THEN "waiter" ELSE "cook"

Init == /\ flag = [w \in Workers |-> FALSE]
        /\ turn = "cook"
        /\ at = [w \in Workers |-> "outside"]

Raise(w) == /\ at[w] = "outside"
            /\ flag' = [flag EXCEPT ![w] = TRUE]
            /\ at' = [at EXCEPT ![w] = "flag is up"]
            /\ UNCHANGED turn

GiveWay(w) == /\ at[w] = "flag is up"
              /\ turn' = Other(w)
              /\ at' = [at EXCEPT ![w] = "waiting"]
              /\ UNCHANGED flag

Enter(w) == /\ at[w] = "waiting"
            /\ ~flag[Other(w)] \/ turn = w
            /\ at' = [at EXCEPT ![w] = "inside"]
            /\ UNCHANGED <<flag, turn>>

Leave(w) == /\ at[w] = "inside"
            /\ flag' = [flag EXCEPT ![w] = FALSE]
            /\ at' = [at EXCEPT ![w] = "outside"]
            /\ UNCHANGED turn

Next == \E w \in Workers : Raise(w) \/ GiveWay(w) \/ Enter(w) \/ Leave(w)
Spec == Init /\ [][Next]_vars
Fair == Spec /\ \A w \in Workers : WF_vars(GiveWay(w) \/ Enter(w) \/ Leave(w))

OnlyOne == ~(at["cook"] = "inside" /\ at["waiter"] = "inside")
NobodyWaitsForever == \A w \in Workers : at[w] = "waiting" ~> at[w] = "inside"
=============================================================================
