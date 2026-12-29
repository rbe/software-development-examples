#lang racket
(define (shipping total express)
  (+ (if (> total 50) 0 5)
     (if express 8 0)))

(displayln (shipping 50 #f))
