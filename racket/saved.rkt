#lang racket
(require "query.rkt")

(define-syntax-rule (define-query name tree)
  (define (name note)
    (matches? 'tree note)))

(define-query outside (and terrace (not winter)))
(define-query in-june (and (since 2026-06) (before 2026-07)))

(define notes (read-notes "../aimee/collection"))
(map note-name (filter outside notes))
(map note-name (filter in-june (filter outside notes)))
