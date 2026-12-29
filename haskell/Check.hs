import Query
import Test.QuickCheck

word, day :: Gen String
word = elements ["roof", "terrace", "winter"]
day = elements ["2026-05-14", "2026-06-11", "2026-07-03"]

instance Arbitrary Note where
  arbitrary = Note <$> oneof [return Nothing, Just <$> day] <*> listOf word
  shrink (Note d found) = [Note d fewer | fewer <- shrinkList (const []) found]

instance Arbitrary Query where
  arbitrary = sized tree
  shrink (Not inner) = [inner]
  shrink (And left right) = [left, right]
  shrink (Or left right) = [left, right]
  shrink _ = []

tree :: Int -> Gen Query
tree 0 = oneof [Word <$> word, Since <$> day, Before <$> day]
tree size = oneof [tree 0, Not <$> tree (size - 1), And <$> half <*> half, Or <$> half <*> half]
  where half = tree (size `div` 2)

sameAnswer :: Query -> Note -> Bool
sameAnswer query note = matches (simplify query) note == matches query note

main :: IO ()
main = quickCheck sameAnswer
