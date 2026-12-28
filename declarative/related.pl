% Which notes belong together, in Prolog.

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

% Two notes are related if they mention the same topic.
related(A, B) :-
    mentions(A, Topic),
    mentions(B, Topic),
    A \= B.
