# Exercise, part B: Dijkstra's flag. Swap values until all "red" are first,
# then all "white", then all "blue". One pass, no second list.
def sort_flag(stones):
    red = 0
    white = 0
    blue = len(stones)
    # In every round: [:red] is red, [red:white] is white, [blue:] is blue,
    # and nobody has looked at [white:blue].
    while white < blue:
        assert set(stones[:red]) <= {"red"}
        assert set(stones[red:white]) <= {"white"}
        assert set(stones[blue:]) <= {"blue"}
        stone = stones[white]
        if stone == "red":
            stones[red], stones[white] = stones[white], stones[red]
            red += 1
            white += 1
        elif stone == "white":
            white += 1
        else:
            blue -= 1
            stones[white], stones[blue] = stones[blue], stones[white]
    return stones


if __name__ == "__main__":
    print(sort_flag(["blue", "white", "red", "blue", "red", "white", "red"]))
