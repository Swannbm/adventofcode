"""Jour 1 — énoncé : puzzle.md

python code.py            parties débloquées : tests, puis vrai input si tous OK
python code.py -p 2       seulement la partie 2
python code.py --test     tests seulement
python code.py --submit   envoie la réponse de la partie pas encore validée
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aoc import lines, solve  # noqa: E402

# Exemple long : collé dans un fichier plutôt qu'en dur ici
EXAMPLE = (Path(__file__).parent / "input_test.txt").read_text()
TESTS = {
    1: [(EXAMPLE, 186276)],
    2: [(EXAMPLE, 193050)],
}


def parse(text):
    return lines(text)


def get_tab(data, reverse=True):
    tab = {}
    for row in data:
        if row not in tab:
            tab[row] = 0
        tab[row] += 1
    return sorted(tab.items(), key=lambda x: x[1], reverse=reverse)


def sum_top_3(sorted_items):
    total = 0
    for i, (item, cnt) in enumerate(sorted_items):
        if i == 0:
            total = int(item)
        elif i < 3:
            total *= int(item)
        else:
            break
    return total


def part1(text):
    data = parse(text)
    tab = get_tab(data, reverse=True)
    total = sum_top_3(tab)
    return total


def part2(text):
    data = parse(text)
    tab = get_tab(data, reverse=False)
    total = sum_top_3(tab)
    return total


if __name__ == "__main__":
    solve(__file__, part1, part2, TESTS)
