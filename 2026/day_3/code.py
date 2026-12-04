"""Jour 3 — énoncé : puzzle.md

python code.py            parties débloquées : tests, puis vrai input si tous OK
python code.py -p 2       seulement la partie 2
python code.py --test     tests seulement
python code.py --submit   envoie la réponse de la partie pas encore validée
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aoc import lines, solve  # noqa: E402

# Exemples de puzzle.md : {partie: [(input, réponse attendue), ...]}
# (les """...""" indentés sont dé-indentés automatiquement)
TESTS = {
    1: [
        (
            """
            #...#
            .....
            .....
            .....
            #...#
            """,
            1,
        ),
        (
            """
            .#..#
            .....
            .....
            .#..#
            .....
            """,
            1,
        ),
        (
            """
            .....
            .....
            .##..
            .##..
            .....
            """,
            1,
        ),
        (
            """
            #.###
            .##.#
            ##.##
            .#.#.
            .##.#
            """,
            1,
        ),
        (
            """
            #..#
            .##.
            .##.
            #..#
            """,
            2,
        ),
        (
            """
            #...#
            .....
            ..#.#
            .....
            #.#.#
            """,
            2,
        ),
        (
            """
            #...#..
            .......
            ..#...#
            .......
            #...#..
            .......
            ..#...#
            """,
            2,
        ),
        (
            """
            .##..
            .##.#
            .....
            #.##.
            ..##.
            """,
            2,
        ),
        (
            """
            #.#.#
            .....
            #.#.#
            .....
            #.#.#
            """,
            5,
        ),
        (
            """
            #####
            #####
            #####
            #####
            #####
            """,
            30,
        ),
    ],
    2: [
        (
            """
            #...#
            .....
            .....
            .....
            #...#
            """,
            1,
        ),
        (
            """
            .#...
            ....#
            .....
            #....
            ...#.
            """,
            1,
        ),
        (
            """
            ..#..
            .....
            #...#
            .....
            ..#..
            """,
            1,
        ),
        (
            """
            ....#..
            .......
            #......
            .......
            ......#
            .......
            ..#....
            """,
            1,
        ),
        (
            """
            #..#..#
            .......
            .......
            #..#..#
            .......
            .......
            #..#..#
            """,
            6,
        ),
        (
            """
            ..#....
            ....#..
            .#....#
            ...#...
            #....#.
            ..#....
            ....#..
            """,
            6,
        ),
        (
            """
            #.###
            .##.#
            ##.##
            .#.#.
            .##.#
            """,
            5,
        ),
        (
            """
            #######
            #######
            #######
            #######
            #######
            #######
            #######
            """,
            196,
        ),
    ],
}


def extract_trees(forest):
    trees = []
    for y, line in enumerate(forest):
        for x, c in enumerate(line):
            if c == "#":
                trees.append((x, y))
    return set(trees)


def part1(text):
    squares_cnt = 0
    forest = lines(text)
    trees = extract_trees(forest)
    max_x = len(forest[0])
    max_y = len(forest)

    for x, y in trees:
        # trouver la distance maximale possible pour un carré de forêt
        # en tenant compte des limites de la forêt et de notre emplacement actuel
        max_size = min(max_x - x, max_y - y)
        for size in range(1, max_size + 1):
            # vérifier s'il y a un arbre aux 4 sommets du carré
            if (
                (x, y) in trees
                and (x + size, y) in trees
                and (x, y + size) in trees
                and (x + size, y + size) in trees
            ):
                squares_cnt += 1
    return squares_cnt


def part2(text):
    squares_cnt = 0
    # set : test "in" en temps constant (une liste parcourt tous les arbres)
    trees = set(extract_trees(lines(text)))

    # chaque paire d'arbres (A, B) est vue comme un côté possible d'un carré
    for ax, ay in trees:
        for bx, by in trees:
            # vecteur du côté A -> B
            dx, dy = bx - ax, by - ay
            # on garde un seul sens par côté : dx > 0 et dy >= 0
            # (élimine aussi A == B et la paire inverse B -> A)
            if not (dx > 0 and dy >= 0):
                continue
            # côté tourné de 90° : (dx, dy) -> (-dy, dx)
            # les deux autres sommets sont A + w et B + w (w = (-dy, dx))
            if (ax - dy, ay + dx) in trees and (bx - dy, by + dx) in trees:
                squares_cnt += 1
    return squares_cnt


def part2_swann(text):
    squares_cnt = 0
    forest = lines(text)
    trees = extract_trees(forest)
    max_x = len(forest[0])
    max_y = len(forest)
    for x, y in trees:
        # trouver la distance maximale possible pour un carré de forêt
        # en tenant compte des limites de la forêt et de notre emplacement actuel
        max_size = max(max_x - x, max_y - y)

        for size in range(1, max_size + 1):
            for rotation in range(0, size):
                possible_square = [
                    (x, y),
                    (x + size - rotation, y + rotation),
                    (x - rotation, y + size - rotation),
                    (x + size - rotation * 2, y + size),
                ]
                hors_grille = [
                    p
                    for p in possible_square
                    if not (0 <= p[0] < max_x and 0 <= p[1] < max_y)
                ]
                if hors_grille:
                    continue
                ok = all(ps in trees for ps in possible_square)
                # if DEBUG:
                #     show(forest, trees, possible_square, x, y, size, rotation, ok)
                if ok:
                    squares_cnt += 1
    return squares_cnt


DEBUG = True


def show(forest, trees, possible_square, x, y, size, rotation, ok):
    """Affiche la grille pour un carré candidat :
    '.' ni arbre ni sommet   '+' arbre mais pas sommet
    'x' sommet sans arbre    '*' sommet sur un arbre
    """
    max_x = len(forest[0])
    max_y = len(forest)
    possible = set(possible_square)
    trees = set(trees)
    hors_grille = [
        p for p in possible_square if not (0 <= p[0] < max_x and 0 <= p[1] < max_y)
    ]
    print(
        f"départ=({x},{y}) size={size} rotation={rotation} "
        f"-> {'COMPTÉ' if ok else 'non'}"
    )
    print(f"  sommets: {possible_square}")
    if hors_grille:
        print(f"  hors grille: {hors_grille}")
    for j in range(max_y):
        row = ""
        for i in range(max_x):
            p = (i, j)
            if p in possible:
                row += "*" if p in trees else "x"
            else:
                row += "+" if p in trees else "."
        print("  " + row)
    print()


if __name__ == "__main__":
    solve(__file__, part1, part2, TESTS)
