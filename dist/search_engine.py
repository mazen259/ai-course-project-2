"""Smart Vacuum Cleaner: deterministic search on a weighted indoor floor plan."""
from collections import deque
from heapq import heappop, heappush
from math import inf
from time import perf_counter

ALGORITHMS = ("DFS", "BFS", "UCS", "IDA*", "A*", "Greedy")
# '.' = tile, '~' = rug, '#' = furniture. Cell IDs are zero-based, row-major.
SCENARIOS = {
    "studio": {"name": "Studio sweep", "rows": [".....", ".~~~.", ".##..", "....."],
               "start": 5, "dirt": [9, 19]},
    "detour": {"name": "Furniture detour", "rows": [".....", ".###.", "...#.", "....."],
               "start": 5, "dirt": [9]},
    "mixed": {"name": "Mixed flooring", "rows": ["..~..", ".#~#.", "..~..", "....."],
              "start": 15, "dirt": [0, 4, 18]},
    "clean": {"name": "Already clean", "rows": [".....", ".~~~.", ".##..", "....."],
              "start": 5, "dirt": []},
}
DIRECTIONS = (("Up", -1, 0), ("Right", 0, 1), ("Down", 1, 0), ("Left", 0, -1))


class Room:
    def __init__(self, scenario):
        self.rows = scenario["rows"]
        self.width = len(self.rows[0])
        self.initial = (scenario["start"], sum(1 << n for n in scenario["dirt"]))

    def successors(self, state):
        position, dirt = state
        bit = 1 << position
        if dirt & bit:
            yield "Clean", (position, dirt ^ bit), 1
        row, col = divmod(position, self.width)
        for action, dy, dx in DIRECTIONS:
            y, x = row + dy, col + dx
            if 0 <= y < len(self.rows) and 0 <= x < self.width:
                floor = self.rows[y][x]
                if floor != "#":
                    yield action, (y * self.width + x, dirt), 3 if floor == "~" else 1

    def heuristic(self, state):
        """Farthest remaining patch (Manhattan) plus one Clean per patch."""
        position, dirt = state
        y, x = divmod(position, self.width)
        farthest = count = 0
        while dirt:
            bit = dirt & -dirt
            dy, dx = divmod(bit.bit_length() - 1, self.width)
            farthest = max(farthest, abs(y - dy) + abs(x - dx))
            count += 1
            dirt ^= bit
        return farthest + count


def trace(parent, state):
    actions = []
    while parent[state] is not None:
        state, action = parent[state]
        actions.append(action)
    return actions[::-1]


def dfs(room):
    # Explicit iterator stack preserves depth-first successor order.
    initial = room.initial
    parent = {initial: None}
    stack = [(initial, None)]
    expanded = 0
    while stack:
        state, children = stack[-1]
        if not state[1]:
            return trace(parent, state), expanded, True
        if children is None:
            children = room.successors(state)
            stack[-1] = (state, children)
            expanded += 1
        child = next(children, None)
        if child is None:
            stack.pop()
            continue
        action, neighbor, _ = child
        if neighbor not in parent:
            parent[neighbor] = state, action
            stack.append((neighbor, None))
    return [], expanded, False


def bfs(room):
    queue = deque([room.initial])
    parent = {room.initial: None}
    expanded = 0
    while queue:
        state = queue.popleft()
        if not state[1]:
            return trace(parent, state), expanded, True
        expanded += 1
        for action, neighbor, _ in room.successors(state):
            if neighbor not in parent:
                parent[neighbor] = state, action
                queue.append(neighbor)
    return [], expanded, False


def best_first(room, algorithm):
    # UCS, A* and Greedy share the queue; their priority functions differ.
    def priority(state, cost):
        if algorithm == "UCS":
            return cost
        h = room.heuristic(state)
        return h if algorithm == "Greedy" else cost + h

    initial = room.initial
    frontier = [(priority(initial, 0), 0, 0, initial)]
    parent, best = {initial: None}, {initial: 0}
    expanded = sequence = 0
    while frontier:
        _, _, cost, state = heappop(frontier)
        if cost != best[state]:
            continue
        if not state[1]:
            return trace(parent, state), expanded, True
        expanded += 1
        for action, neighbor, step in room.successors(state):
            if algorithm == "Greedy" and neighbor in parent:
                continue
            new_cost = cost + step
            if new_cost < best.get(neighbor, inf):
                best[neighbor] = new_cost
                parent[neighbor] = state, action
                sequence += 1
                heappush(frontier, (priority(neighbor, new_cost), sequence, new_cost, neighbor))
    return [], expanded, False


def ida_star(room):
    path, active = [], {room.initial}
    expanded = 0

    def visit(state, cost, bound):
        nonlocal expanded
        score = cost + room.heuristic(state)
        if score > bound:
            return score
        if not state[1]:
            return None
        expanded += 1
        next_bound = inf
        for action, neighbor, step in room.successors(state):
            if neighbor in active:
                continue
            active.add(neighbor)
            path.append(action)
            candidate = visit(neighbor, cost + step, bound)
            if candidate is None:
                return None
            next_bound = min(next_bound, candidate)
            path.pop()
            active.remove(neighbor)
        return next_bound

    bound = room.heuristic(room.initial)
    while bound < inf:
        bound = visit(room.initial, 0, bound)
        if bound is None:
            return path, expanded, True
    return [], expanded, False


def search(scenario_id, algorithm):
    room = Room(SCENARIOS[scenario_id])
    if algorithm not in ALGORITHMS:
        raise ValueError("Unknown algorithm")
    solvers = {"DFS": dfs, "BFS": bfs, "IDA*": ida_star}
    before = perf_counter()
    if algorithm in solvers:
        actions, expanded, solved = solvers[algorithm](room)
    else:
        actions, expanded, solved = best_first(room, algorithm)
    elapsed = (perf_counter() - before) * 1000
    # Replay the resulting actions outside the timer to supply the UI frames.
    state = room.initial
    frames = [state]
    spent = 0
    for action in actions:
        _, state, step = next(item for item in room.successors(state) if item[0] == action)
        frames.append(state)
        spent += step
    return {"algorithm": algorithm, "solved": solved, "actions": actions, "frames": frames,
            "cost": spent if solved else None, "expanded": expanded, "ms": elapsed}
