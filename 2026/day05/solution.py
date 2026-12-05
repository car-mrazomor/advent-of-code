import re
from collections import deque
from itertools import product


_buttons = open("input.txt", "r").read().split("\n")[0].split(" ")


def press_append(value, a):
    if value == 0:
        return a
    return int(str(value) + str(a))


def press_mul(*args):
    value = int(args[0])
    a = int(args[1])
    return value * a


def press_div(*args):
    value = int(args[0])
    a = int(args[1])
    return value // a


def press_replace(*args):
    value = args[0]
    a = args[1]
    b = args[2]
    return int(str(value).replace(str(a), str(b)))


def press_oct(*args):
    value = int(args[0])
    return int(oct(value)[2:])  # oct(123) == '0o173'


def press_bksp(*args):
    value = int(args[0])
    return value // 10


operations = {
    "*": press_mul,
    "/": press_div,
    "->": press_replace,
    "oct": press_oct,
    "bksp": press_bksp
}


def part1():
    array = []
    for i in range(4):
        buttons = product(_buttons, repeat=i)
        for p in buttons:
            value = 0
            for b in p:
                b = re.sub(r"\[(.*?)\]", r"\g<1>", b)
                matched = False
                if "->" in b:
                    parts = b.split("->")
                    if len(parts) == 2:
                        value = press_replace(value, *parts)
                    else:
                        value = press_replace(value, *parts[:2])
                    matched = True
                else:
                    for k, v in operations.items():
                        if k in b:
                            arg = b.replace(k, "")
                            value = v(value, arg)
                            matched = True
                            break
                if not matched:
                    value = press_append(value, b)

            array.append(int(value))

    return sum(set(array))


def part2():
    LIMIT = 9999
    visited = {0}
    queue = deque([0])

    while queue:
        value = queue.popleft()
        for button in _buttons:
            b = re.sub(r"\[(.*?)\]", r"\g<1>", button)

            if "->" in b:
                a, replacement = b.split("->")
                new_value = press_replace(value, a, replacement)

            elif b.startswith("*"):
                new_value = press_mul(value, b[1:])

            elif b.startswith("/"):
                new_value = press_div(value, b[1:])

            elif b == "oct":
                new_value = press_oct(value)

            elif b == "bksp":
                new_value = press_bksp(value)

            else:
                new_value = press_append(value, b)

            if int(new_value) > LIMIT:
                new_value = value

            if new_value not in visited:
                visited.add(int(new_value))
                queue.append(new_value)

    return sum(visited)


if __name__ == "__main__":
    print(part1())
    print(part2())
