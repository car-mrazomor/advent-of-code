import sys
from collections import deque

INF = float('inf')

def hungarian(cost):
    """Min-cost assignment of n rows to distinct columns (n <= m)."""
    n, m = len(cost), len(cost[0])
    u, v = [0] * (n + 1), [0] * (m + 1)
    p, way = [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta; v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    return sum(cost[p[j] - 1][j - 1] for j in range(1, m + 1) if p[j])

def bfs(grid, start):
    H, W = len(grid), len(grid[0])
    dist = {start: 0}
    q = deque([start])
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < len(grid[nr]) and grid[nr][nc] != '#' \
                    and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                q.append((nr, nc))
    return dist

def region_cost(block):
    grid = block.splitlines()
    robots = [(r, c) for r, l in enumerate(grid) for c, ch in enumerate(l) if ch == '@']
    shelters = [(r, c) for r, l in enumerate(grid) for c, ch in enumerate(l) if ch == 'S']
    cost = []
    for rb in robots:
        d = bfs(grid, rb)
        cost.append([d.get(s, 10**9) for s in shelters])
    # Robots are interchangeable, so the min-cost matching of shortest
    # distances is achievable (blocked robots can swap roles at no extra cost).
    return hungarian(cost)

def solve(text):
    result = 1
    for block in text.strip().split('\n\n'):
        c = region_cost(block)
        result *= c
    return result


def region_cost2(block):
    """Broadcast mode: every robot gets the same instruction.
    A* over the joint state (tuple of robot positions)."""
    import heapq
    grid = block.splitlines()
    H = len(grid)
    W = max(len(l) for l in grid)
    grid = [l.ljust(W, '#') for l in grid]
    robots = [(r, c) for r in range(H) for c in range(W) if grid[r][c] == '@']
    shelters = {(r, c) for r in range(H) for c in range(W) if grid[r][c] == 'S'}

    def free(r, c):
        return 0 <= r < H and 0 <= c < W and grid[r][c] != '#'

    # Each robot lives in its own walled-off area; per robot precompute the
    # move table and the distance to the nearest shelter (for the heuristic).
    comps = [bfs(grid, rb) for rb in robots]
    for i, ci in enumerate(comps):
        for j, rb in enumerate(robots):
            if i != j and rb in ci:
                raise ValueError('robots share an area; collision rules not handled')
    DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
    moves = []
    hdist = []
    for comp in comps:
        mv = {p: [(p[0] + dr, p[1] + dc) if free(p[0] + dr, p[1] + dc) else p
                  for dr, dc in DIRS] for p in comp}
        moves.append(mv)
        # multi-source BFS from the shelters in this area
        d = {s: 0 for s in comp if s in shelters}
        if not d:
            raise ValueError('robot cannot reach any shelter')
        q = deque(d)
        while q:
            p = q.popleft()
            for n in mv[p]:
                if n not in d:
                    d[n] = d[p] + 1
                    q.append(n)
        hdist.append(d)

    def h(state):
        return max(hdist[i][p] for i, p in enumerate(state))

    start = tuple(robots)
    g = {start: 0}
    pq = [(h(start), 0, start)]
    while pq:
        f, gs, st = heapq.heappop(pq)
        if gs > g[st]:
            continue
        if all(p in shelters for p in st):
            return gs
        for k in range(4):
            nst = tuple(moves[i][p][k] for i, p in enumerate(st))
            ng = gs + 1
            if ng < g.get(nst, INF):
                g[nst] = ng
                heapq.heappush(pq, (ng + h(nst), ng, nst))
    raise ValueError('no solution')

def solve2(text):
    result = 1
    for block in text.strip().split('\n\n'):
        result *= region_cost2(block)
    return result

if __name__ == '__main__':
    text = open(sys.argv[1] if len(sys.argv) > 1 else 'input.txt').read()
    print('Part 1:', solve(text))
    print('Part 2:', solve2(text))