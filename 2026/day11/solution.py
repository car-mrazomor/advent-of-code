import re
import sys

LINE = re.compile(r'acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)(?: if acc ([<>]) (-?\d+))?$')

def parse(text):
    prog = []
    for line in text.strip().splitlines():
        m = LINE.match(line.strip())
        if not m:
            raise ValueError(f'bad line: {line!r}')
        add, sub, op, y = m.groups()
        prog.append(('add', int(add)) if add is not None else ('sub', int(sub)))
        prog[-1] += (op, int(y) if y is not None else None)
    return prog

def run(prog, acc):
    for kind, x, op, y in prog:
        if op == '<' and not acc < y:
            continue
        if op == '>' and not acc > y:
            continue
        acc = acc + x if kind == 'add' else x - acc
    return acc


INF = float('inf')

def normalize(intervals):
    """(lo, hi, count) possibly overlapping -> sorted disjoint list, counts summed."""
    ev = {}
    for lo, hi, c in intervals:
        ev[lo] = ev.get(lo, 0) + c
        ev[hi + 1] = ev.get(hi + 1, 0) - c
    out, cur = [], 0
    keys = sorted(ev)
    for i, k in enumerate(keys):
        cur += ev[k]
        if cur and i + 1 < len(keys):
            nxt = keys[i + 1] - 1
            if out and out[-1][2] == cur and out[-1][1] + 1 == k:
                out[-1] = (out[-1][0], nxt, cur)
            else:
                out.append((k, nxt, cur))
    return out

def preimage_count(prog, target):
    """cnt(v) = how many inputs currently give acc == v, kept as disjoint
    intervals of acc values with a count. Each instruction moves the part of
    acc-space where its condition holds (shift or mirror) and re-merges."""
    state = [(-INF, INF, 1)]
    for kind, X, op, Y in prog:
        if op == '<':
            cond = (-INF, Y - 1)
        elif op == '>':
            cond = (Y + 1, INF)
        else:
            cond = (-INF, INF)
        out = []
        for lo, hi, c in state:
            clo, chi = max(lo, cond[0]), min(hi, cond[1])
            if clo > chi:
                out.append((lo, hi, c))
                continue
            if lo < clo:
                out.append((lo, clo - 1, c))
            if chi < hi:
                out.append((chi + 1, hi, c))
            if kind == 'add':
                out.append((clo + X, chi + X, c))
            else:
                out.append((X - chi, X - clo, c))
        state = normalize(out)
    for lo, hi, c in state:
        if lo <= target <= hi:
            return c
    return 0

if __name__ == '__main__':
    prog = parse(open(sys.argv[1] if len(sys.argv) > 1 else 'input.txt').read())
    print('Part 1:', run(prog, 2026))
    print('Part 2:', preimage_count(prog, 2026))