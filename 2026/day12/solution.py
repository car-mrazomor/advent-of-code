import sys
import heapq
from collections import deque

N_, E_, S_, W_ = 0, 1, 2, 3                     # sides / directions
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
EXPANSIONS = 8
TOP = 'T'


def parse(text):
    """Returns {name: (recursive_grid, mundane_grid)}."""
    rooms = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('Room "'):
            name = line[6:line.index('"', 6)]
            grids, cur = [], []
            i += 1
            while i < len(lines) and len(grids) < 2:
                l = lines[i].strip()
                if l.startswith('Room "'):
                    break
                if l:
                    cur.append(l)
                elif cur:
                    grids.append(cur); cur = []
                i += 1
            if cur:
                grids.append(cur)
            rooms[name] = (grids[0], grids[1])
        else:
            i += 1
    return rooms


class Workshop:
    def __init__(self, rooms, top=TOP, expansions=EXPANSIONS):
        self.rooms = rooms
        self.top = top
        self.n = len(rooms[top][0])                  # template size
        self.k = len(rooms[top][1])                  # mundane room size
        self.levels = expansions + 1                 # level of the top block
        self.sz = [self.n ** L for L in range(self.levels + 1)]
        self.analyse_rooms()
        self.compute_pure()
        self.cache = {}

    # ---------- mundane rooms ----------
    def analyse_rooms(self):
        k = self.k
        self.room_dist = {}      # name -> 4x4 door distance (None = unreachable)
        self.pipe_room = {}
        door_pos = None
        for name, (_, g) in self.rooms.items():
            assert len(g) == k and all(len(r) == k for r in g), name
            doors = [
                [(0, c) for c in range(k) if g[0][c] != '#'],
                [(r, k - 1) for r in range(k) if g[r][k - 1] != '#'],
                [(k - 1, c) for c in range(k) if g[k - 1][c] != '#'],
                [(r, 0) for r in range(k) if g[r][0] != '#'],
            ]
            assert all(len(d) == 1 for d in doors), f'room {name}: need one door per side'
            doors = [d[0] for d in doors]
            pos = (doors[0][1], doors[1][0], doors[2][1], doors[3][0])
            if door_pos is None:
                door_pos = pos
            assert pos == door_pos, 'door positions differ between rooms'
            dist = []
            for s in range(4):
                d = {doors[s]: 0}
                q = deque([doors[s]])
                while q:
                    r, c = q.popleft()
                    for dr, dc in DIRS:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < k and 0 <= nc < k and g[nr][nc] != '#' and (nr, nc) not in d:
                            d[(nr, nc)] = d[(r, c)] + 1
                            q.append((nr, nc))
                dist.append([d.get(doors[t]) if t != s else 0 for t in range(4)])
            self.room_dist[name] = dist
            self.pipe_room[name] = all(
                sum(1 for t in range(4) if t != s and dist[s][t] is not None) <= 1
                for s in range(4))
        assert door_pos[0] == door_pos[2] and door_pos[1] == door_pos[3], \
            'doors of neighbouring rooms do not line up'

    # ---------- fast path: every block behaves like a 4-door room ----------
    def gadget_solve(self):
        """If, in every template, the boundary sub-blocks away from the middle
        have their outward door sealed (connected to nothing), then a block at
        any level only talks to the outside through the 4 middle doors. Then
        each block is summarised by a 4x4 door-distance matrix, built level by
        level with Dijkstra on the n x n template. Returns None if the
        condition does not hold."""
        n = self.n
        mid = n // 2
        g = dict(self.room_dist)                   # level 0: the rooms themselves
        border = [lambda b: (0, b), lambda b: (b, n - 1),
                  lambda b: (n - 1, b), lambda b: (b, 0)]
        ports = [(0, mid, N_), (mid, n - 1, E_), (n - 1, mid, S_), (mid, 0, W_)]
        for L in range(1, self.levels + 1):
            ng = {}
            for x, (tmpl, _) in self.rooms.items():
                for s in range(4):                 # check the "sealed" condition
                    for b in range(n):
                        if b == mid:
                            continue
                        r, c = border[s](b)
                        gy = g[tmpl[r][c]]
                        if any(gy[s][u] is not None for u in range(4) if u != s):
                            return None
                mat = []
                for src in ports:
                    dist = {src: 0}
                    pq = [(0, src)]
                    while pq:
                        d, node = heapq.heappop(pq)
                        if d > dist[node]:
                            continue
                        r, c, s = node
                        gy = g[tmpl[r][c]]
                        nbrs = [((r, c, u), d + gy[s][u])
                                for u in range(4) if u != s and gy[s][u] is not None]
                        dr, dc = DIRS[s]
                        r2, c2 = r + dr, c + dc
                        if 0 <= r2 < n and 0 <= c2 < n:
                            nbrs.append(((r2, c2, (s + 2) % 4), d + 1))
                        for nd, dd in nbrs:
                            if dd < dist.get(nd, float('inf')):
                                dist[nd] = dd
                                heapq.heappush(pq, (dd, nd))
                    mat.append([0 if p == src else dist.get(p) for p in ports])
                ng[x] = mat
            g = ng
        return g[self.top][W_][E_]

    # ---------- general path (pipes + junctions), used when the above fails ----------
    def compute_pure(self):
        """pure = contains no junction room at any depth."""
        pure = dict(self.pipe_room)
        changed = True
        while changed:
            changed = False
            for x in pure:
                if pure[x] and any(not pure[ch] for row in self.rooms[x][0] for ch in row):
                    pure[x] = False
                    changed = True
        self.pure = pure

    def matching(self, x, L):
        """(P, D) for a pipe block of type x at level L. Port id = side*m + offset;
        P[p] = partner port (-1 dead end), D[p] = steps between the door cells."""
        key = (x, L)
        if key in self.cache:
            return self.cache[key]
        if L == 0:
            dist = self.room_dist[x]
            P, D = [-1] * 4, [0] * 4
            for s in range(4):
                for t in range(4):
                    if t != s and dist[s][t] is not None:
                        P[s], D[s] = t, dist[s][t]
            self.cache[key] = (P, D)
            return P, D
        n, m, mp = self.n, self.sz[L], self.sz[L - 1]
        tmpl = self.rooms[x][0]
        subs = [[self.matching(tmpl[r][c], L - 1) for c in range(n)] for r in range(n)]
        P = [-2] * (4 * m)
        D = [0] * (4 * m)
        last = n - 1
        for pid in range(4 * m):
            if P[pid] != -2:
                continue
            s, i = divmod(pid, m)
            b, j = divmod(i, mp)
            if s == 0:   r, c = 0, b
            elif s == 1: r, c = b, last
            elif s == 2: r, c = last, b
            else:        r, c = b, 0
            loc = s * mp + j
            tot = 0
            while True:
                Ps, Ds = subs[r][c]
                q = Ps[loc]
                if q < 0:
                    P[pid] = -1
                    break
                tot += Ds[loc]
                s2, j2 = divmod(q, mp)
                if s2 == 0:
                    if r == 0:
                        out = c * mp + j2; break
                    r -= 1; loc = 2 * mp + j2
                elif s2 == 2:
                    if r == last:
                        out = 2 * m + c * mp + j2; break
                    r += 1; loc = j2
                elif s2 == 1:
                    if c == last:
                        out = m + r * mp + j2; break
                    c += 1; loc = 3 * mp + j2
                else:
                    if c == 0:
                        out = 3 * m + r * mp + j2; break
                    c -= 1; loc = mp + j2
                tot += 1
            if P[pid] == -1:
                continue
            P[pid] = out; P[out] = pid
            D[pid] = D[out] = tot
        self.cache[key] = (P, D)
        return P, D

    def atomic(self, x, L):
        return L == 0 or self.pure[x]

    def locate(self, R, C):
        x, L, r0, c0 = self.top, self.levels, 0, 0
        while not self.atomic(x, L):
            ss = self.sz[L - 1]
            r, c = (R - r0) // ss, (C - c0) // ss
            x = self.rooms[x][0][r][c]
            L -= 1; r0 += r * ss; c0 += c * ss
        return x, L, r0, c0

    def blocks(self):
        """All atomic blocks (x, L, r0, c0) of the full map."""
        out = []
        stack = [(self.top, self.levels, 0, 0)]
        while stack:
            x, L, r0, c0 = stack.pop()
            if self.atomic(x, L):
                out.append((x, L, r0, c0))
                continue
            ss = self.sz[L - 1]
            for r, row in enumerate(self.rooms[x][0]):
                for c, ch in enumerate(row):
                    stack.append((ch, L - 1, r0 + r * ss, c0 + c * ss))
        return out

    def is_junction(self, x, L):
        return L == 0 and not self.pipe_room[x]

    def trace(self, x, L, r0, c0, pid, tot):
        """Follow a pipe from port pid of an atomic pipe block.
        Returns ('J', (R, C, side), tot) / ('R', tot) / ('L', tot) / None."""
        full = self.sz[self.levels]
        while True:
            if self.is_junction(x, L):
                return ('J', (r0, c0, pid), tot)   # level-0 room: port id == side
            m = self.sz[L]
            P, D = self.matching(x, L)
            q = P[pid]
            if q < 0:
                return None
            tot += D[pid]
            s2, j2 = divmod(q, m)
            if s2 == 0:   R, C = r0, c0 + j2
            elif s2 == 1: R, C = r0 + j2, c0 + m - 1
            elif s2 == 2: R, C = r0 + m - 1, c0 + j2
            else:         R, C = r0 + j2, c0
            dr, dc = DIRS[s2]
            R2, C2 = R + dr, C + dc
            if not (0 <= R2 < full and 0 <= C2 < full):
                if s2 == E_:
                    return ('R', tot)
                if s2 == W_:
                    return ('L', tot)
                return None
            tot += 1
            x, L, r0, c0 = self.locate(R2, C2)
            s_in = (s2 + 2) % 4
            off = (C2 - c0) if s_in in (0, 2) else (R2 - r0)
            pid = s_in * self.sz[L] + off

    def step_out(self, R, C, s):
        """Pipe result when leaving junction room (R, C) through door s."""
        full = self.sz[self.levels]
        dr, dc = DIRS[s]
        R2, C2 = R + dr, C + dc
        if not (0 <= R2 < full and 0 <= C2 < full):
            if s == E_:
                return ('R', 0)
            if s == W_:
                return ('L', 0)
            return None
        x, L, r0, c0 = self.locate(R2, C2)
        s_in = (s + 2) % 4
        off = (C2 - c0) if s_in in (0, 2) else (R2 - r0)
        return self.trace(x, L, r0, c0, s_in * self.sz[L] + off, 1)

    def pipe_solve(self):
        best = float('inf')
        dist = {}
        heap = []

        def push(node, d):
            if d < dist.get(node, float('inf')):
                dist[node] = d
                heapq.heappush(heap, (d, node))

        for x, L, r0, c0 in self.blocks():
            if c0 != 0:
                continue
            if self.is_junction(x, L):
                push((r0, c0, W_), 0)
                continue
            m = self.sz[L]
            P, _ = self.matching(x, L)
            for j in range(m):
                pid = 3 * m + j
                q = P[pid]
                if q < 0 or q // m == W_:     # dead end or straight back to the left
                    continue
                res = self.trace(x, L, r0, c0, pid, 0)
                if res is None:
                    continue
                if res[0] == 'J':
                    push(res[1], res[2])
                elif res[0] == 'R':
                    best = min(best, res[1])

        memo = {}
        while heap:
            d, node = heapq.heappop(heap)
            if d >= best:
                break
            if d > dist[node]:
                continue
            R, C, s = node
            x = self.locate(R, C)[0]
            rd = self.room_dist[x]
            for t in range(4):                     # move inside the junction room
                if t != s and rd[s][t] is not None:
                    push((R, C, t), d + rd[s][t])
            if node not in memo:                   # leave through this door
                memo[node] = self.step_out(R, C, s)
            res = memo[node]
            if res is None:
                continue
            if res[0] == 'J':
                push(res[1], d + res[2])
            elif res[0] == 'R':
                best = min(best, d + res[1])
        return best

    def solve(self):
        ans = self.gadget_solve()
        return ans if ans is not None else self.pipe_solve()


def brute(rooms, top, expansions):
    """Plain BFS on the fully drawn map (only for small tests)."""
    grid = [top]
    for _ in range(expansions + 1):
        new = []
        for row in grid:
            sub = [''.join(rooms[ch][0][i] for ch in row) for i in range(len(rooms[row[0]][0]))]
            new.extend(sub)
        grid = new
    cells = []
    k = len(rooms[top][1])
    for row in grid:
        for i in range(k):
            cells.append(''.join(rooms[ch][1][i] for ch in row))
    H = len(cells)
    dist = {}
    q = deque()
    for r in range(H):
        if cells[r][0] != '#':
            dist[(r, 0)] = 0; q.append((r, 0))
    while q:
        r, c = q.popleft()
        if c == H - 1:
            return dist[(r, c)]
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < H and cells[nr][nc] != '#' and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                q.append((nr, nc))


if __name__ == '__main__':
    rooms = parse(open(sys.argv[1] if len(sys.argv) > 1 else 'input.txt').read())
    print('Part 1:', Workshop(rooms).solve())