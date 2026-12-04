"""Helpers Advent of Code.

Trois briques indépendantes :
  - parsing : lines(), ints(), blocks(), grid(), neighbors() — fonctions pures sur du texte
  - Puzzle  : le site. fetch() est le SEUL endroit qui télécharge (+ submit)
  - solve() : le runner appelé par chaque day_N/code.py, 100 % hors ligne
"""
import argparse
import html
import json
import re
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

YEAR = 2026
ROOT = Path(__file__).parent
BASE_URL = "https://adventofcode.com"
# Demandé par l'auteur d'AoC pour tout outil automatisé : identifie qui fait les requêtes.
USER_AGENT = "github.com/Swannbm/adventofcode (helpers python perso)"


# =============================================================================
# Parsing
# =============================================================================
def lines(text):
    """Lignes non vides."""
    return [line for line in text.splitlines() if line.strip()]


def ints(text):
    """Tous les entiers du texte, signe compris : "3,4 -> -5" -> [3, 4, -5]."""
    return [int(x) for x in re.findall(r"-?\d+", text)]


def blocks(text):
    """Blocs séparés par une ligne vide, chacun sous forme de liste de lignes."""
    return [lines(block) for block in re.split(r"\n\s*\n", text.strip())]


def grid(text):
    """Grille -> {(x, y): caractère}, x vers la droite, y vers le bas."""
    return {
        (x, y): char
        for y, line in enumerate(lines(text))
        for x, char in enumerate(line)
    }


def neighbors(pos, diag=False):
    """Positions voisines de (x, y). À filtrer avec `if p in g` sur une grille."""
    x, y = pos
    deltas = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diag:
        deltas += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    return [(x + dx, y + dy) for dx, dy in deltas]


# =============================================================================
# Affichage
# =============================================================================
def green(text):
    return f"\033[92m{text}\033[0m"


def red(text):
    return f"\033[91m{text}\033[0m"


def strip_tags(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def html_to_markdown(text):
    """Conversion minimale du HTML des énoncés AoC en Markdown lisible."""
    pre_blocks = []

    def keep_pre(match):  # protège les exemples avant de toucher au reste
        pre_blocks.append(strip_tags(match.group(1)).rstrip("\n"))
        return f"\n\n@@PRE{len(pre_blocks) - 1}@@\n\n"

    text = re.sub(r"<pre><code>(.*?)</code></pre>", keep_pre, text, flags=re.DOTALL)
    text = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n\n## \1\n\n", text)
    text = re.sub(r"<code><em>(.*?)</em></code>", r"**`\1`**", text)
    text = re.sub(r"<em><code>(.*?)</code></em>", r"**`\1`**", text)
    text = re.sub(r"</?em[^>]*>", "**", text)
    text = re.sub(r"</?code>", "`", text)
    text = re.sub(r"<li>", "\n- ", text)
    text = re.sub(r"</p>|</ul>", "\n\n", text)
    text = strip_tags(text)
    for i, block in enumerate(pre_blocks):
        text = text.replace(f"@@PRE{i}@@", f"```\n{block}\n```")
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"




# =============================================================================
# Puzzle : le site
# =============================================================================
CODE_TEMPLATE = '''"""Jour {day} — énoncé : puzzle.md

python code.py            parties débloquées : tests, puis vrai input si tous OK
python code.py -p 2       seulement la partie 2
python code.py --test     tests seulement
python code.py --submit   envoie la réponse de la partie pas encore validée
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aoc import lines, solve  # noqa: E402

# Exemples de puzzle.md : {{partie: [(input, réponse attendue), ...]}}
# (les \"\"\"...\"\"\" indentés sont dé-indentés automatiquement)
TESTS = {{
    1: [
        # ("exemple", 42),
    ],
    2: [],
}}


def parse(text):
    return lines(text)


def part1(text):
    data = parse(text)


def part2(text):
    data = parse(text)


if __name__ == "__main__":
    solve(__file__, part1, part2, TESTS)
'''


class Puzzle:
    """Un jour d'Advent of Code. Fichiers dans day_N/ :

    puzzle.html / puzzle.md : énoncé (brut / lisible)
    input_a.txt             : ton input
    code.py                 : ta solution (créée depuis CODE_TEMPLATE si absente)

    Seuls fetch() et submit() touchent au réseau ; le reste lit le cache.
    """

    def __init__(self, day, year=YEAR):
        self.day = day
        self.year = year
        self.dir = ROOT / f"day_{day}"

    # --- HTTP ----------------------------------------------------------------
    def _request(self, path="", data=None):
        url = f"{BASE_URL}/{self.year}/day/{self.day}{path}"
        cookie_path = ROOT.parent / ".cookie_value"
        if not cookie_path.exists():
            raise FileNotFoundError(
                f"{cookie_path} introuvable : copie .cookie_value.sample "
                "et mets-y ton cookie de session adventofcode.com"
            )
        req = urllib.request.Request(
            url,
            data=urllib.parse.urlencode(data).encode() if data else None,
            headers={
                "Cookie": f"session={cookie_path.read_text().strip()}",
                "User-Agent": USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(req) as response:
                return response.read().decode()
        except urllib.error.HTTPError as e:
            raise RuntimeError(
                f"{url} -> HTTP {e.code} (cookie expiré ? jour pas encore ouvert ?)"
            ) from e

    # --- Téléchargement ------------------------------------------------------
    def init(self):
        """Crée day_N/ et code.py (hors ligne). Ne touche pas à un code.py existant."""
        self.dir.mkdir(parents=True, exist_ok=True)
        code_path = self.dir / "code.py"
        if code_path.exists():
            print("code.py     : déjà là")
        else:
            code_path.write_text(CODE_TEMPLATE.format(day=self.day))
            print("code.py     : créé")

    def fetch(self):
        """Télécharge l'énoncé (toujours, pour voir la partie 2 débloquée),
        l'input (une seule fois) et crée code.py s'il n'existe pas."""
        self.dir.mkdir(parents=True, exist_ok=True)
        self._save_page(self._request())
        print(f"puzzle.md   : {len(self.articles())} partie(s) débloquée(s)")

        input_path = self.dir / "input_a.txt"
        if input_path.exists():
            print("input_a.txt : déjà là")
        else:
            input_path.write_text(self._request("/input"))
            print("input_a.txt : téléchargé")
        self.init()

    def _save_page(self, page):
        (self.dir / "puzzle.html").write_text(page)
        md = "\n\n".join(html_to_markdown(a) for a in self._articles(page))
        for i, answer in enumerate(self._answers(page), 1):
            md += f"\n> Réponse validée partie {i} : `{answer}`\n"
        (self.dir / "puzzle.md").write_text(md)

    # --- Cache ---------------------------------------------------------------
    def _read(self, filename):
        path = self.dir / filename
        if not path.exists():
            raise FileNotFoundError(
                f"{path} absent : lance d'abord `python fetch.py {self.day}` "
                "(ou la config de debug « AoC: fetch »)"
            )
        return path.read_text()

    def page(self):
        return self._read("puzzle.html")

    @property
    def input(self):
        """Ton input personnel."""
        return self._read("input_a.txt")

    @staticmethod
    def _articles(page):
        return re.findall(r'<article class="day-desc">(.*?)</article>', page, re.DOTALL)

    @staticmethod
    def _answers(page):
        return re.findall(r"Your puzzle answer was <code>(.*?)</code>", page)

    def articles(self):
        """[partie 1, partie 2 si débloquée]."""
        return self._articles(self.page())

    def answers(self):
        """Réponses déjà validées sur le site."""
        return self._answers(self.page())

    def unlocked(self, part):
        return len(self.articles()) >= part

    def solved(self, part):
        return len(self.answers()) >= part

    # --- Réponse -------------------------------------------------------------
    def submit(self, part, answer):
        """Envoie la réponse. Retourne True si elle est correcte."""
        answer = str(answer)
        if self.solved(part):  # déjà résolu : on compare sans rien envoyer
            known = self.answers()[part - 1]
            ok = known == answer
            print((green if ok else red)(
                f"Partie {part} déjà résolue (réponse : {known}) -> "
                f"{'identique' if ok else 'différent'}"
            ))
            return ok

        page = self._request("/answer", data={"level": part, "answer": answer})
        message = re.search(r"<article><p>(.*?)</p></article>", page, re.DOTALL)
        message = strip_tags(message.group(1)) if message else page
        message = re.sub(r"\s+", " ", message).strip()
        ok = "That's the right answer" in message
        print((green if ok else red)(message))
        if ok:
            self._save_page(self._request())  # débloque la partie 2 dans le cache
        return ok


# =============================================================================
# Runner (hors ligne)
# =============================================================================
def _timed(func, text):
    start = time.perf_counter()
    result = func(text)
    return result, time.perf_counter() - start


def _short(text, width=30):
    text = text.strip().replace("\n", "⏎")
    return text if len(text) <= width else text[: width - 1] + "…"


def _run_tests(part, func, tests):
    """Lance chaque (input, attendu). Retourne True si tous passent."""
    if not tests:
        print(red(f"Aucun test pour la partie {part} : remplis TESTS[{part}] depuis puzzle.md"))
        return True  # on ne bloque pas le vrai input pour autant
    all_ok = True
    for text, expected in tests:
        # permet d'écrire les exemples en """...""" indentés dans TESTS
        text = textwrap.dedent(text).strip("\n") + "\n"
        result, elapsed = _timed(func, text)
        ok = str(result) == str(expected)
        all_ok &= ok
        print((green if ok else red)(
            f"Test {_short(text):<30} -> {result} (attendu : {expected}) "
            f"{'OK' if ok else 'KO'}  [{elapsed:.3f}s]"
        ))
    return all_ok


def _run_part(puzzle, part, func, tests, test=False, submit=False):
    print(f"=== Jour {puzzle.day} - partie {part} ===")
    if not puzzle.unlocked(part):
        print(red("Partie pas encore débloquée : valide la partie 1 puis relance fetch."))
        return

    if not _run_tests(part, func, tests) or test:
        return

    answer, elapsed = _timed(func, puzzle.input)
    if answer is None:
        print(red("La fonction retourne None : pas encore implémentée ?"))
        return
    if puzzle.solved(part):
        # déjà validée : on vérifie juste qu'on n'a rien cassé en refactorant
        known = puzzle.answers()[part - 1]
        ok = str(answer) == known
        print((green if ok else red)(
            f"Réponse : {answer} (validée : {known}) {'OK' if ok else 'KO'}  [{elapsed:.3f}s]"
        ))
    else:
        print(f"Réponse : {answer}  [{elapsed:.3f}s]")
        if submit:
            puzzle.submit(part, answer)
        else:
            print("Ajoute --submit pour l'envoyer.")


def load_tests(day_dir):
    """Tests saisis depuis la barre latérale VS Code : day_N/tests.json
    [{"part": 1, "file": "input_test_p1_1.txt", "expected": "42"}, ...]"""
    path = Path(day_dir) / "tests.json"
    if not path.exists():
        return {}
    tests = {}
    for t in json.loads(path.read_text()):
        text = (Path(day_dir) / t["file"]).read_text()
        tests.setdefault(int(t["part"]), []).append((text, t["expected"]))
    return tests


def solve(file, part1, part2, tests=None):
    """Point d'entrée de day_N/code.py : `solve(__file__, part1, part2, TESTS)`.

    tests = {1: [(input, attendu), ...], 2: [...]}

    python code.py            parties débloquées : tests, puis vrai input si tous OK
    python code.py -p 2       seulement la partie 2
    python code.py --test     tests seulement
    python code.py --submit   envoie la réponse de la partie pas encore validée
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--part", type=int, choices=[1, 2])
    parser.add_argument("-t", "--test", action="store_true", help="tests seulement")
    parser.add_argument("-s", "--submit", action="store_true", help="envoyer la réponse")
    args = parser.parse_args()

    day_dir = Path(file).resolve().parent
    tests = {part: list(t) for part, t in (tests or {}).items()}
    for part, extra in load_tests(day_dir).items():
        tests.setdefault(part, []).extend(extra)
    puzzle = Puzzle(int(day_dir.name.split("_")[-1]))
    funcs = {1: part1, 2: part2}
    parts = [args.part] if args.part else [1, 2]
    for part in parts:
        if part == 2 and not args.part and not puzzle.unlocked(2):
            break  # run normal : on ne mentionne pas la partie 2 tant qu'elle est verrouillée
        _run_part(puzzle, part, funcs[part], tests.get(part, []), test=args.test, submit=args.submit)
