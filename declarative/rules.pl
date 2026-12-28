% Solution of the exercise: three more rules, and one that works in both directions.

mentions(heating, valve).
mentions(heating, cellar).
mentions(heating, paint).
mentions(main_valve, valve).
mentions(hall_paint, paint).
mentions(hall_paint, cellar).
mentions(winter_terrace, terrace).
mentions(terrace_boards, terrace).
mentions(roof_cafe, terrace).
mentions(roof_cafe, library).
mentions(library_card, library).
mentions(flowers, jana).
mentions(books, jana).
mentions(beer_garden, outside).
mentions(wine_bar, yard).

kind_of(terrace, outside).
kind_of(yard, outside).

needs(beer_garden, cash).
offers(bank, cash).

% Two notes are related if they mention the same topic.
related(A, B) :-
    mentions(A, Topic),
    mentions(B, Topic),
    A \= B.

% One note needs what the other offers.
related(A, B) :-
    needs(A, Thing),
    offers(B, Thing).

% The topic of one note is a kind of the topic of the other.
related(A, B) :-
    mentions(A, Topic),
    kind_of(Topic, Wider),
    mentions(B, Wider).

% The topics of both notes are kinds of the same thing.
related(A, B) :-
    mentions(A, First),
    mentions(B, Second),
    First \= Second,
    kind_of(First, Wider),
    kind_of(Second, Wider).

% It does not matter which of the two is named first.
together(A, B) :- related(A, B).
together(A, B) :- related(B, A).
