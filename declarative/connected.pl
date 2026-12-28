% Faulty on purpose: this rule asks itself first, and the search never ends.
:- [related].

connected(A, B) :- connected(A, Step), related(Step, B).
connected(A, B) :- related(A, B).
