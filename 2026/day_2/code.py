"""Jour 2 — énoncé : puzzle.md

python code.py            parties débloquées : tests, puis vrai input si tous OK
python code.py -p 2       seulement la partie 2
python code.py --test     tests seulement
python code.py --submit   envoie la réponse de la partie pas encore validée
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aoc import lines, solve  # noqa: E402


pattern = "roygbv"


best_order = {
    "r": 0,
    "v": 1,
    "b": 2,
    "g": 3,
    "y": 4,
    "o": 5,
}

def parse(text):
    return text.strip().strip("\n")


def walk(text):
    i = 0
    for c in text:
        i += 1
        while c != pattern[i % len(pattern)]:
            i += 1
    return i

def part1(text):
    return walk(parse(text))


TESTS = {
    1: [
        ("obbvb", 16),
        ("roygbv", 11),
        ("vbgyor", 30),
        ("vvvvvv", 35),
    ],
    2: [
        ("rybryb", 32),
        ("vrvbvg", 33),
        ("groovyyoyo", 55),
        ("roygbvroygbvroygbv", 103),
    ],
}

def part2(text):
    data = parse(text)
    data = sorted(data, key=lambda x: best_order[x])
    return walk(data)


if __name__ == "__main__":
    solve(__file__, part1, part2, TESTS)
