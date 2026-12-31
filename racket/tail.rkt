#lang racket
(provide down total)

(define (down n)
  (if (= n 0)
      "done"
      (down (- n 1))))

(define (total n)
  (if (= n 0)
      0
      (+ n (total (- n 1)))))
