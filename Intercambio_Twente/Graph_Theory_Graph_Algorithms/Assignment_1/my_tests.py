# Luís Filipe Silva Forti   - 3981932
# Ariful Islam Riane        - 3981886

from maze_solver import min_cost_all_keys

grids = [
    {
        "grid": [
            "S.a#.",
            "##~#.",
            ".A..E"
        ],
        "expected": 8,
        "name": "Example 1"
    },
    {
        "grid": [
            "S..##",
            ".##.#",
            "..A.E"
        ],
        "expected": -1,
        "name": "Example 2"
    },
    {
        "grid": [
            "E.~.S",
            ".#.#.",
            "b...E"
        ],
        "expected": 8,
        "name": "Example 3"
    },

    #================================
    #           Our grids
    #================================

    {
        "grid": [
            "S.#...",
            "#.#.#.",
            "#...#E"
        ],
        "expected": 11,
        "name": "No keys"
    },
    {
        "grid": [
            "S....b",
            "#####.",
            "#a..#E"
        ],
        "expected": -1,
        "name": "Unreachable keys"
    },
    {
        "grid": [
            "S.a#.",
            "##~#.",
            "bA.AE"
        ],
        "expected": 12,
        "name": "Repeated doors"
    },
    {
        "grid": [
            "S..~..E",
            ".##.#..",
            ".a..#~.",
            ".##.##.",
            "...b.A.",
            ".~.#...",
            "......."
        ],
        "expected": 14,
        "name": "Branching paths"
    },
    {
        "grid": [
            "S...#..",
            "##..#.~",
            "a..A...",
            ".##.##.",
            "...b.BE",
            ".~.....",
            "......."
        ],
        "expected": 14,
        "name": "Multiple keys and doors"
    },
    {
        "grid": [
            "S..~...",
            ".##.##.",
            "...#..E",
            "~..#.#.",
            ".#...#.",
            ".#~....",
            "E......"
        ],
        "expected": 8,
        "name": "No keys, multiple exits"
    },
    {
        "grid": [
            "S...#..",
            ".##.#.#",
            "...#..E",
            "#######",
            ".a.....",
            ".#~##..",
            "......."
        ],
        "expected": -1,
        "name": "Isolated key"
    },
    {
        "grid": [
            "S...B..",
            ".##.#..",
            "....Aa.",
            ".##.##.",
            "...A...",
            ".~.####",
            "E.....b"
        ],
        "expected": 40,
        "name": "Repeated doors and backtracking"
    },
    {
        "grid": [],
        "expected": -1,
        "name": "No grid"
    }
]

for test in grids:
    result = min_cost_all_keys(test["grid"])
    print(f"{test['name']:<35} - Expected: {test['expected']:<5} - Result: {result}")