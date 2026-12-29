module Main where

import Data.Char (isAlphaNum, isDigit, toLower)
import Data.List (isSuffixOf, sort)
import GHC.IO.Encoding (setLocaleEncoding, utf8)
import Query
import System.Directory (listDirectory)

-- The core: it only calculates.
wordsIn :: String -> [String]
wordsIn text = words [if isAlphaNum c then toLower c else ' ' | c <- text]

dateIn :: String -> Maybe String
dateIn name
  | [if isDigit c then '0' else c | c <- start] == "0000-00-00" = Just start
  | otherwise = Nothing
  where start = take 10 name

isNote :: String -> Bool
isNote name = ".txt" `isSuffixOf` name || ".md" `isSuffixOf` name

search :: Query -> [(String, Note)] -> [String]
search query notes = [name | (name, note) <- notes, matches query note]

-- The edge: it reads and prints.
readNote :: FilePath -> String -> IO (String, Note)
readNote folder name = do
  text <- readFile (folder ++ "/" ++ name)
  return (name, Note (dateIn name) (wordsIn text))

readNotes :: FilePath -> IO [(String, Note)]
readNotes folder = do
  setLocaleEncoding utf8
  names <- listDirectory folder
  mapM (readNote folder) (sort (filter isNote names))

main :: IO ()
main = do
  notes <- readNotes "../aimee/collection"
  mapM_ putStrLn (search (And (Word "terrace") (Not (Since "2026-06"))) notes)
