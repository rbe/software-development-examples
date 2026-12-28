#lang racket
; The query language of Aimee. A query is a list, and the list is its tree.

(provide (struct-out note) matches? read-notes)

(struct note (name date words))

(define (matches? tree note)
  (match tree
    [(list 'and left right) (and (matches? left note) (matches? right note))]
    [(list 'or left right) (or (matches? left note) (matches? right note))]
    [(list 'not inner) (not (matches? inner note))]
    [(list 'since date) (string>=? (note-date note) (symbol->string date))]
    [(list 'before date) (string<? (note-date note) (symbol->string date))]
    [(? symbol? word)
     (set-member? (note-words note) (string-foldcase (symbol->string word)))]))

; Join accents, ignore case, keep runs of letters and digits.
(define (split text)
  (list->set (regexp-match* #px"(?:\\p{L}|\\p{N})+"
                            (string-foldcase (string-normalize-nfc text)))))

; Every note of the collection has its date at the beginning of its name.
(define (read-notes folder)
  (for/list ([name (map path->string (directory-list folder))]
             #:when (regexp-match? #px"^\\d{4}-\\d{2}-\\d{2}.*[.](txt|md)$" name))
    (note name (substring name 0 10) (split (file->string (build-path folder name))))))

(module+ main
  (match-define (vector folder query) (current-command-line-arguments))
  (define tree (read (open-input-string query)))
  (for ([note (read-notes folder)] #:when (matches? tree note))
    (displayln (note-name note))))
