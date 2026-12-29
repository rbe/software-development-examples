% The same two rules. The line with table tells Prolog how to search.
:- [related].

:- table connected/2.

connected(A, B) :- connected(A, Step), related(Step, B).
connected(A, B) :- related(A, B).
