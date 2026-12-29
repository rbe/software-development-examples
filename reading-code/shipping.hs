shipping :: Int -> Bool -> Int
shipping total express =
  (if total > 50 then 0 else 5) + (if express then 8 else 0)

main :: IO ()
main = print (shipping 50 False)
