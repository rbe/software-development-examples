#lang racket
(provide make-counter)

; Each call returns a new function with a number of its own.
(define (make-counter)
  (define count 0)
  (lambda ()
    (set! count (+ count 1))
    count))
