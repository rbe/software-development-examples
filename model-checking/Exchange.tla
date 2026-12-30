------------------------------ MODULE Exchange ------------------------------
\* The train sends its note to the workshop until the workshop has confirmed it.
EXTENDS Naturals
CONSTANT Texts                          \* how many texts the train writes

VARIABLES written, outbox, workshop, notes, receipts
vars == <<written, outbox, workshop, notes, receipts>>

Init == /\ written = 0
        /\ outbox = FALSE
        /\ workshop = 0
        /\ notes = {}
        /\ receipts = {}

Write == /\ written < Texts
         /\ written' = written + 1
         /\ outbox' = TRUE
         /\ UNCHANGED <<workshop, notes, receipts>>

Send == /\ outbox
        /\ notes' = notes \union {written}
        /\ UNCHANGED <<written, outbox, workshop, receipts>>

Receive(n) ==
        /\ n \in notes
        /\ workshop' = IF n > workshop THEN n ELSE workshop
        /\ receipts' = receipts \union {n}
        /\ UNCHANGED <<written, outbox, notes>>

Confirm(r) ==
        /\ r \in receipts
        /\ r = written
        /\ outbox' = FALSE
        /\ UNCHANGED <<written, workshop, notes, receipts>>

Lose == \/ \E n \in notes : /\ notes' = notes \ {n}
                            /\ UNCHANGED <<written, outbox, workshop, receipts>>
        \/ \E r \in receipts : /\ receipts' = receipts \ {r}
                               /\ UNCHANGED <<written, outbox, workshop, notes>>

Numbers == 1..Texts
Next == Write \/ Send \/ Lose \/ \E n \in Numbers : Receive(n) \/ Confirm(n)

\* Nothing bad happens: an empty outbox means that the workshop has the newest text.
NothingLost == outbox \/ workshop = written

\* Something good happens in the end: from some moment on, all is delivered.
Delivered == <>[](workshop = written /\ ~outbox)

Spec == Init /\ [][Next]_vars
Fair == /\ Spec
        /\ WF_vars(Send)
        /\ \A n \in Numbers : SF_vars(Receive(n)) /\ SF_vars(Confirm(n))
=============================================================================
