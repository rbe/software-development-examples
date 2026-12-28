# Is it bin day?
day = input("Which day is it? ")

match day:
    case "Thursday":
        print("Put the bins out.")
    case "Saturday" | "Sunday":
        print("Nobody comes at the weekend.")
    case _:
        print("Not today.")
