module Query where

data Query
  = Word String
  | And Query Query
  | Or Query Query
  | Not Query
  | Since String
  | Before String
  deriving (Show, Eq)

data Note = Note { date :: Maybe String, wordsOf :: [String] }
  deriving (Show, Eq)

matches :: Query -> Note -> Bool
matches (Word w) note = w `elem` wordsOf note
matches (And left right) note = matches left note && matches right note
matches (Or left right) note = matches left note || matches right note
matches (Not inner) note = not (matches inner note)
matches (Since day) note = maybe False (>= day) (date note)
matches (Before day) note = maybe False (< day) (date note)

simplify :: Query -> Query
simplify (Not (Not inner)) = simplify inner
simplify (Not inner) = Not (simplify inner)
simplify (And left right) = And (simplify left) (simplify right)
simplify (Or left right) = Or (simplify left) (simplify right)
simplify other = other

class Label a where
  label :: a -> String

instance Label Query where
  label (Word w) = w
  label (And left right) = "(" ++ label left ++ " and " ++ label right ++ ")"
  label (Or left right) = "(" ++ label left ++ " or " ++ label right ++ ")"
  label (Not inner) = "(not " ++ label inner ++ ")"
  label (Since day) = "since:" ++ day
  label (Before day) = "before:" ++ day
