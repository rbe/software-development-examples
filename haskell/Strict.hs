import Data.List (foldl')

main :: IO ()
main = print (foldl' (+) 0 [1 .. 10000000 :: Int])
