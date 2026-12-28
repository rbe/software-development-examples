# The paths of a garden as a graph, and the shortest way through it.
from collections import deque

PATHS = {
    "gate": ["shed", "pond"],
    "shed": ["gate", "compost"],
    "pond": ["gate", "roses"],
    "compost": ["shed", "roses", "bees"],
    "roses": ["pond", "compost"],
    "bees": ["compost"],
}


def way(paths, start, goal):
    came_from = {start: None}
    waiting = deque([start])
    while waiting:
        place = waiting.popleft()
        for neighbor in paths[place]:
            if neighbor not in came_from:
                came_from[neighbor] = place
                waiting.append(neighbor)
    if goal not in came_from:
        return []

    steps = []
    while goal is not None:
        steps.append(goal)
        goal = came_from[goal]
    return steps[::-1]


if __name__ == "__main__":
    print(way(PATHS, "gate", "bees"))
