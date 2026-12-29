module Rank where

import Data.List (sortOn)

score :: [String] -> [String] -> Int
score wanted found = length (filter (`elem` wanted) found)

rank :: [String] -> [(String, [String])] -> [String]
rank wanted notes = map fst (sortOn best notes)
  where best (name, found) = (negate (score wanted found), name)
