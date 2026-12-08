seed = None
password_start = None
password_len = None


def init_data():
    global seed, password_start, password_len
    input_data = open("input.txt", "r").read().split("\n")
    for inp in input_data:
        if not inp or inp == "":
            continue
        if "seed" in inp.lower():
            seed = inp.lstrip("Seed:").strip()
        elif "start" in inp.lower():
            password_start = int(inp.lstrip("Password start:").strip())
        else:
            password_len = int(inp.lstrip("Password length:").strip())


def part1():
    global seed
    str_len = password_start + password_len + 4
    i = 0

    while len(seed) < str_len:
        seed += seed[i:i+1+i][::-1]
        i += 1

    return seed[password_start-1:][:password_len]


def len_after(k, seed_len):
    return seed_len + k * (k + 1) // 2

def unmap(pos, seed_len):
    s = pos - seed_len
    k = int(((8 * s + 1) ** 0.5 - 1) // 2)
    while len_after(k, seed_len) <= pos:
        k += 1
    while len_after(k - 1, seed_len) > pos:
        k -= 1
    j = pos - len_after(k - 1, seed_len)
    return 2 * k - 2 - j

def char_at(seed, pos):
    n = len(seed)
    while pos >= n:
        pos = unmap(pos, n)
    return seed[pos]

def password(seed, start, length, extra=0):
    target = start + extra
    out = []
    for i in range(length):
        out.append(char_at(seed, target - 1 + i))
    return "".join(out)


def part2():
    return password(seed, password_start, password_len, extra=10**14)


if __name__ == "__main__":
    init_data()
    print(part1())
    print(part2())