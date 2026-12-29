#lang racket
(provide show either)

; Print a piece of code and its value, and hand the value on.
(define-syntax-rule (show code)
  (let ([value code])
    (printf "~s = ~s\n" 'code value)
    value))

; The first value, or the second one if the first is #f.
(define-syntax-rule (either first second)
  (let ([found first])
    (if found found second)))
