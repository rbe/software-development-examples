#lang racket
; Who pays how much?
(define (with-tip total)
  (+ total (* total 1/10)))

(define (share total people)
  (/ (with-tip total) people))

(displayln (share 80 4))
