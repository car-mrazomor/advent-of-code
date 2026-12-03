grid = open("input.txt", "r").read().split("\n")


def part1():
    counter = 0
    rows = len(grid)
    cols = len(grid[0])
    for i in range(rows):
        for j in range(cols):
            if grid[i][j] == "#":
                for n in range(1, min(rows - i, cols - j)):
                    _vars = [(i+n, j), (i, j+n), (i+n, j+n)]
                    if all([grid[p[0]][p[1]] == "#" for p in _vars]):
                        counter += 1

    return counter


def part2():
    rows = len(grid)
    cols = len(grid[0])
    counter = 0
    trees = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "#"]
    for i in range(len(trees)):
        r1, c1 = trees[i]

        for j in range(i + 1, len(trees)):
            r2, c2 = trees[j]

            if (r1 + r2) % 2 != (c1 + c2) % 2:
                continue

            x1 = (r1 + r2 + c1 - c2) // 2   # row of C
            y1 = (c1 + c2 + r2 - r1) // 2   # col of C
            x_2 = (r1 + r2 - c1 + c2) // 2   # row of D
            y_2 = (c1 + c2 - r2 + r1) // 2   # col of D

            if x1 >= 0 and y1 >= 0 and x_2 >= 0 and y_2 >= 0:
                if x1 < rows and y1 < cols and x_2 < rows and y_2 < cols:
                    if grid[x1][y1] == "#" and grid[x_2][y_2] == "#":
                        counter += 1

    return counter // 2


if __name__ == "__main__":
    print(part1())
    print(part2())