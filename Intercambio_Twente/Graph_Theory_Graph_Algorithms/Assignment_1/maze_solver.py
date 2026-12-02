# Luís Filipe Silva Forti   - 3981932
# Ariful Islam Riane        - 3981886

import heapq

def min_cost_all_keys(grid: list[str]) -> int:
    # If there is no grid to analyze
    if not grid or not grid[0]: 
        return -1

    # The grid is always rectangular
    rows, cols = len(grid), len(grid[0])

    # Find start
    start = None
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 'S':
                start = (r, c)

    # Find the complete key mask
    all_keys = 0
    for row in grid:
        for cell in row:
            if cell.islower():
                all_keys |= 1 << (ord(cell) - ord('a'))

    # Initialize Dijkstra
    collected_keys = 0
    cost = 0
    # Ordered by cost, stores (position, keys collected), with (position) = (r, c)
    priority_queue = [(cost, start, collected_keys)]
    # Dictionary with the smallest cost for each combination (position, keys collected)
    dist = {(start, collected_keys): cost}

    # All possible directions of movement
    directions = [
        (-1, 0), (1, 0),
        (0, -1), (0, 1)
    ]

    # If the queue ever goes empty, then there is no solution
    while priority_queue:
        # Get the lowest cost values
        cost, (r, c), collected_keys = heapq.heappop(priority_queue)

        # Ignore outdated entries
        if cost > dist[((r, c), collected_keys)]:
            continue

        # Reached destination
        if grid[r][c] == 'E' and collected_keys == all_keys:
            return cost

        # Explore neighbors
        for dr, dc in directions:
            nr, nc = r + dr, c + dc

            # Check boundaries
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue

            cell = grid[nr][nc]

            # Cannot cross walls
            if cell == '#':
                continue

            # Cannot cross locked doors
            if cell in "ABCD":
                key_bit = 1 << (ord(cell.lower()) - ord('a'))

                if not (collected_keys & key_bit):
                    continue

            # Calculate movement cost and new keys
            new_collected_keys = collected_keys

            if cell == '~':
                movement_cost = 3
            else:
                movement_cost = 1

                if cell.islower():
                    new_collected_keys |= 1 << (ord(cell) - ord('a'))

            new_cost = cost + movement_cost 

            neighbor = (nr, nc)
            new_state = (neighbor, new_collected_keys)

            # Update if found a cheaper path
            if new_state not in dist or new_cost < dist[new_state]:
                dist[new_state] = new_cost
                heapq.heappush(priority_queue, (new_cost, neighbor, new_collected_keys))

    # If the queue is empty, then there is no solution
    return -1