import Rank
import Test.QuickCheck

notes :: Gen [(String, [String])]
notes = listOf ((,) <$> name <*> listOf word)
  where
    name = elements ["bins", "cafe", "pool"]
    word = elements ["roof", "winter"]

sameOrder :: [(String, [String])] -> Bool
sameOrder found = rank ["roof"] (reverse found) == rank ["roof"] found

main :: IO ()
main = quickCheck (forAll notes sameOrder)
