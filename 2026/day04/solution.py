def min_k(line):
    n = len(line)
    for k in range(1, n + 1):
        pattern = {}
        ok = True
        for i, c in enumerate(line):
            if c == '?':
                continue
            r = i % k
            if r not in pattern:
                pattern[r] = c
            elif pattern[r] != c:
                ok = False
                break
        if ok:
            return k


lines = open("input.txt", "r").read()


def part1(lines):
    return sum(min_k(l) for l in lines.split("\n") if l)

def part2(lines):
    return sum(min_k(l) for l in lines.replace("\n", "").split("\n") if l)


print(part1(lines))
print(part2(lines))
