-- Which things should be back by now?
data Loan = Loan { thing :: String, days :: Int }

late :: Loan -> Bool
late loan = days loan > 14

main :: IO ()
main = mapM_ (putStrLn . thing) (filter late loans)
  where
    loans = [Loan "ladder" 3, Loan "drill" 20, Loan "tent" 15]
