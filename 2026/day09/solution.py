import sys
from collections import deque

# directions: U, D, L, R
CONN = {'|': 'UD', '-': 'LR', 'F': 'DR', '7': 'DL', 'L': 'UR', 'J': 'UL'}
COST = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}
DELTA = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}
OPP = {'U': 'D', 'D': 'U', 'L': 'R', 'R': 'L'}

def solve(text):
    grid = [l for l in text.splitlines() if l.strip()]
    H, W = len(grid), len(grid[0])
    dom = {}
    for r in range(H):
        for c in range(W):
            ch = grid[r][c]
            if ch == '#':
                continue
            dom[(r, c)] = set(CONN) if ch == '.' else {ch}

    def ok(shape, pos):
        """shape at pos must agree with every neighbour's possible shapes."""
        r, c = pos
        for d, (dr, dc) in DELTA.items():
            n = (r + dr, c + dc)
            want = d in CONN[shape]
            if n not in dom:           # edge or obstruction
                if want:
                    return False
            elif not any((OPP[d] in CONN[s]) == want for s in dom[n]):
                return False
        return True

    q = deque(dom)
    inq = set(dom)
    while q:
        p = q.popleft(); inq.discard(p)
        new = {s for s in dom[p] if ok(s, p)}
        if new != dom[p]:
            dom[p] = new
            r, c = p
            for dr, dc in DELTA.values():
                n = (r + dr, c + dc)
                if n in dom and n not in inq:
                    q.append(n); inq.add(n)

    total = 0
    for (r, c), s in dom.items():
        if len(s) == 1:
            total += COST[next(iter(s))] * (1 + r + 1000 * c)
    return total


def solve2(text):
    """Fill every damaged trace so all traces form one closed loop.
    Edge-based search: each cell needs exactly 2 'on' edges, no premature subloops."""
    sys.setrecursionlimit(1_000_000)
    grid = [l for l in text.splitlines() if l.strip()]
    H, W = len(grid), len(grid[0])
    idx = {}
    for r in range(H):
        for c in range(W):
            if grid[r][c] != '#':
                idx[(r, c)] = len(idx)
    N = len(idx)
    pos = list(idx)
    edges = []                      # (a, b)
    inc = [[] for _ in range(N)]    # incident edge ids
    emap = {}                       # (cell, dir) -> edge id
    for (r, c), a in idx.items():
        for d in 'DR':
            dr, dc = DELTA[d]
            b = idx.get((r + dr, c + dc))
            if b is not None:
                e = len(edges); edges.append((a, b))
                inc[a].append(e); inc[b].append(e)
                emap[(a, d)] = e; emap[(b, OPP[d])] = e

    class Bad(Exception):
        pass

    def assign(st, work):
        es, deg, unk, partner, cnt = st['es'], st['deg'], st['unk'], st['partner'], st
        while work:
            e, v = work.pop()
            if es[e] != -1:
                if es[e] != v:
                    raise Bad
                continue
            a, b = edges[e]
            es[e] = v
            unk[a] -= 1; unk[b] -= 1
            if v == 1:
                if deg[a] >= 2 or deg[b] >= 2:
                    raise Bad
                ea, eb = partner[a], partner[b]
                if ea == b:                       # closes a loop
                    if cnt['on'] + 1 != N:
                        raise Bad
                deg[a] += 1; deg[b] += 1
                cnt['on'] += 1
                if ea != b:
                    partner[ea] = eb; partner[eb] = ea
                    # forbid the edge that would close this path prematurely
                    if cnt['on'] + 1 < N:
                        for f in inc[ea]:
                            if es[f] == -1 and eb in edges[f]:
                                work.append((f, 0))
            for x in (a, b):
                if deg[x] + unk[x] < 2:
                    raise Bad
                if unk[x]:
                    if deg[x] == 2:
                        work.extend((f, 0) for f in inc[x] if es[f] == -1)
                    elif deg[x] + unk[x] == 2:
                        work.extend((f, 1) for f in inc[x] if es[f] == -1)

    st = {'es': [-1] * len(edges), 'deg': [0] * N,
          'unk': [len(inc[i]) for i in range(N)],
          'partner': list(range(N)), 'on': 0}
    work = []
    for (r, c), a in idx.items():
        ch = grid[r][c]
        if ch in CONN:
            for d in 'UDLR':
                e = emap.get((a, d))
                if d in CONN[ch]:
                    if e is None:
                        raise ValueError(f'trace at {(r, c)} points off-board/into #')
                    work.append((e, 1))
                elif e is not None:
                    work.append((e, 0))
    assign(st, work)

    def copy(st):
        return {'es': st['es'][:], 'deg': st['deg'][:], 'unk': st['unk'][:],
                'partner': st['partner'][:], 'on': st['on']}

    def search(st):
        # pick an undecided edge at the most constrained cell
        best, bscore = None, 99
        for i in range(N):
            if st['unk'][i] and st['deg'][i] < 2:
                score = st['unk'][i] - st['deg'][i]
                if score < bscore:
                    best, bscore = i, score
                    if score <= 1:
                        break
        if best is None:
            return st if st['on'] == N else None
        e = next(f for f in inc[best] if st['es'][f] == -1)
        for v in (1, 0):
            s2 = copy(st)
            try:
                assign(s2, [(e, v)])
            except Bad:
                continue
            res = search(s2)
            if res:
                return res
        return None

    res = search(st)
    if res is None:
        raise ValueError('no solution')
    total = 0
    for a, (r, c) in enumerate(pos):
        dirs = ''.join(d for d in 'UDLR' if (a, d) in emap and res['es'][emap[(a, d)]] == 1)
        shape = next(s for s, cd in CONN.items() if set(cd) == set(dirs))
        total += COST[shape] * (1 + r + 1000 * c)
    return total

if __name__ == '__main__':
    text = open(sys.argv[1] if len(sys.argv) > 1 else 'input.txt').read()
    print('Part 1:', solve(text))
    print('Part 2:', solve2(text))