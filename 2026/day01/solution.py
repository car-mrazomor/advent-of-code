from collections import Counter


input_puzzle = [int(p) for p in open("input.txt", "r").read().splitlines() if p]
counter = Counter(input_puzzle)


def most_common_count():
    x = [(k,v) for k,v in counter.items()]
    x = sorted(x, key=lambda kv: kv[1], reverse=True)[:3]
    m = 1
    for i in x:
        m *= i[0]

    return m


def least_common_count():
    x = [(k, v) for k,v in counter.items()]
    x = sorted(x, key=lambda kv: kv[1])[:3]
    m = 1
    for i in x:
        m *= i[0]

    return m


if __name__ == "__main__":
    print(most_common_count())
    print(least_common_count())
