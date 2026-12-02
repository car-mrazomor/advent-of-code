from collections import Counter


input_data = open("input.txt", "r").read().split("\n")[0]
_map = {
    "r": 0,
    "o": 1,
    "y": 2,
    "g": 3,
    "b": 4,
    "v": 5
}


def calc_dist(t, i):
    dist = (t-i) % 6
    return 6 if dist == 0 else dist


def part1():
    _input_data = "r" + input_data
    array = []
    for _last, _next in zip(_input_data, _input_data[1:]):
        i = _map[_last]
        t = _map[_next]
        dist = calc_dist(t, i)
        array.append(dist)

    return sum(array)


def part2():
    counter = Counter(input_data)
    counter = sorted(counter.items(), key=lambda x: 6 if _map[x[0]] == 0 else _map[x[0]], reverse=True)
    _input_data = "r" + "".join([k for k,v in counter for _ in range(v)])
    array = []
    for _last, _next in zip(_input_data, _input_data[1:]):
        i = _map[_last]
        t = _map[_next]
        dist = calc_dist(t, i)
        array.append(dist)

    return sum(array)


if __name__ == "__main__":
    print(part1())
    print(part2())
