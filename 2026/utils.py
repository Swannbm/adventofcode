import html
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

YEAR = 2026
ROOT = Path(__file__).parent
BASE_URL = "https://adventofcode.com"
# Demandé par l'auteur d'AoC pour tout outil automatisé : identifie qui fait les requêtes.
USER_AGENT = "github.com/Swannbm/adventofcode (helpers python perso)"


def pgreen(text, **kwargs):
    print(f"\033[92m{text}\033[0m", **kwargs)


def pred(text, **kwargs):
    print(f"\033[91m{text}\033[0m", **kwargs)


def strip_tags(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def html_to_markdown(text):
    """Conversion minimale du HTML des énoncés AoC en Markdown lisible."""
    blocks = []

    def keep_pre(match):  # protège les exemples avant de toucher au reste
        blocks.append(strip_tags(match.group(1)).rstrip("\n"))
        return f"\n\n@@PRE{len(blocks) - 1}@@\n\n"

    text = re.sub(r"<pre><code>(.*?)</code></pre>", keep_pre, text, flags=re.DOTALL)
    text = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n\n## \1\n\n", text)
    text = re.sub(r"<code><em>(.*?)</em></code>", r"**`\1`**", text)
    text = re.sub(r"<em><code>(.*?)</code></em>", r"**`\1`**", text)
    text = re.sub(r"</?em[^>]*>", "**", text)
    text = re.sub(r"</?code>", "`", text)
    text = re.sub(r"<li>", "\n- ", text)
    text = re.sub(r"</p>|</ul>", "\n\n", text)
    text = strip_tags(text)
    for i, block in enumerate(blocks):
        text = text.replace(f"@@PRE{i}@@", f"```\n{block}\n```")
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


class Input:
    """Lit 2026/day_{day}/input_a.txt (ou input_test.txt si test=True)."""

    def __init__(self, day=1, year=YEAR, test=False):
        self.day = day
        self.year = year
        self.test = test

    def get_filename(self):
        return "input_test.txt" if self.test else "input_a.txt"

    def day_dir(self):
        return ROOT / f"day_{self.day}"

    def path(self):
        return self.day_dir() / self.get_filename()

    def keep_line(self, row):
        return row != ""

    def get_raw_content(self):
        with open(self.path(), "r") as file:
            self.content = file.read()
        return self.content

    def get_content(self):
        content = self.get_raw_content().split("\n")
        self.rows = [_ for _ in content if self.keep_line(_)]
        return self.rows

    def get_int(self):
        return list(map(int, self.get_content()))

    def iter(self, klass):
        for row in self.get_content():
            yield klass(row)


class InputGrouped(Input):
    def keep_line(self, row):
        return True

    def get_objects(self, klass):
        items = []
        input = []
        for row in self.get_content():
            if row == "":
                if input:
                    items.append(klass(" ".join(input)))
                input = []
            else:
                input.append(row)
        if input:  # dernier bloc sans ligne vide finale
            items.append(klass(" ".join(input)))
        return items


class WebInput(Input):
    """Input téléchargé depuis adventofcode.com (cookie dans .cookie_value).

    - test=False : input personnel, téléchargé une seule fois puis mis en cache.
    - test=True  : premier exemple de l'énoncé (<pre><code>), extrait de la page.
    """

    # --- HTTP -------------------------------------------------------------
    def get_cookie_value(self):
        cookiepath = ROOT.parent / ".cookie_value"
        if not cookiepath.exists():
            raise FileNotFoundError(
                f"{cookiepath} introuvable : copie .cookie_value.sample "
                "et mets-y ton cookie de session adventofcode.com"
            )
        with open(cookiepath, "r") as file:
            return file.readline().strip()

    def request(self, path, data=None):
        url = f"{BASE_URL}/{self.year}/day/{self.day}{path}"
        if data is not None:
            data = urllib.parse.urlencode(data).encode()
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Cookie": f"session={self.get_cookie_value()}",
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

    # --- Énoncé -----------------------------------------------------------
    def puzzle_path(self):
        return self.day_dir() / "puzzle.html"

    def get_puzzle(self, refresh=False):
        """HTML de l'énoncé, mis en cache dans day_N/puzzle.html.

        Une version lisible est écrite à côté dans day_N/puzzle.md.
        """
        path = self.puzzle_path()
        md_path = path.with_suffix(".md")
        if refresh or not path.exists():
            self.day_dir().mkdir(parents=True, exist_ok=True)
            path.write_text(self.request(""))
        page = path.read_text()
        if refresh or not md_path.exists():
            articles = re.findall(
                r'<article class="day-desc">(.*?)</article>', page, re.DOTALL
            )
            answers = re.findall(r"Your puzzle answer was <code>(.*?)</code>", page)
            md = "\n\n".join(html_to_markdown(a) for a in articles)
            for i, answer in enumerate(answers, 1):
                md += f"\n> Réponse validée partie {i} : `{answer}`\n"
            md_path.write_text(md)
        return page

    def get_articles(self, part=1):
        """Liste des <article> de l'énoncé : [partie 1, partie 2 (si débloquée)]."""
        articles = re.findall(
            r'<article class="day-desc">(.*?)</article>', self.get_puzzle(), re.DOTALL
        )
        if len(articles) < part:
            # partie 2 débloquée depuis la mise en cache ? on recharge la page
            articles = re.findall(
                r'<article class="day-desc">(.*?)</article>',
                self.get_puzzle(refresh=True),
                re.DOTALL,
            )
        return articles

    def get_example(self, part=1):
        """Premier bloc <pre><code> de la partie (heuristique : marche presque toujours).

        La partie 2 réutilise souvent l'exemple de la partie 1.
        """
        for article in reversed(self.get_articles(part)[:part]):
            blocks = re.findall(r"<pre><code>(.*?)</code></pre>", article, re.DOTALL)
            if blocks:
                return strip_tags(blocks[0])
        raise ValueError(f"Aucun exemple trouvé pour le jour {self.day}")

    def get_example_answer(self, part=1):
        """Réponse attendue sur l'exemple : dernier <code><em>X</em></code> de la partie."""
        articles = self.get_articles(part)
        if len(articles) < part:
            return None  # partie 2 pas encore débloquée
        answers = re.findall(
            r"<code><em>(.*?)</em></code>|<em><code>(.*?)</code></em>",
            articles[part - 1],
            re.DOTALL,
        )
        if not answers:
            return None
        return strip_tags("".join(answers[-1]))

    def get_known_answers(self):
        """Réponses déjà validées sur le site ("Your puzzle answer was ...")."""
        return re.findall(
            r"Your puzzle answer was <code>(.*?)</code>", self.get_puzzle()
        )

    # --- Input ------------------------------------------------------------
    def get_remote_input(self):
        if self.test:
            content = self.get_example()
        else:
            content = self.request("/input")
        self.day_dir().mkdir(parents=True, exist_ok=True)
        with open(self.path(), "w") as f:
            f.write(content)

    def get_content(self, force_download=False):
        if not self.path().exists() or force_download:
            self.get_remote_input()
        return super().get_content()

    # --- Réponse ----------------------------------------------------------
    def submit(self, part, answer):
        """Envoie la réponse. Retourne True si elle est correcte."""
        answer = str(answer)
        known = self.get_known_answers()
        if len(known) >= part:  # déjà résolu : on compare sans rien envoyer
            ok = known[part - 1] == answer
            (pgreen if ok else pred)(
                f"Partie {part} déjà résolue (réponse : {known[part - 1]}) -> "
                f"{'OK' if ok else 'différent'}"
            )
            return ok

        page = self.request("/answer", data={"level": part, "answer": answer})
        message = re.search(r"<article><p>(.*?)</p></article>", page, re.DOTALL)
        message = strip_tags(message.group(1)) if message else page
        message = re.sub(r"\s+", " ", message).strip()
        ok = "That's the right answer" in message
        (pgreen if ok else pred)(message)
        if ok:
            self.get_puzzle(refresh=True)  # débloque la partie 2 dans le cache
        return ok


def run(klass, part, submit=False):
    """Teste `part` sur l'exemple, puis la lance sur le vrai input.

    Si submit=True et que l'exemple passe, envoie la réponse au site.
    """
    method = klass.part_one if part == 1 else klass.part_two
    print(f"--- Partie {part} ---")

    example = klass(test=True)
    expected = example.get_example_answer(part)
    if expected is None:
        pred("Partie pas encore débloquée (résous la partie 1 d'abord).")
        return
    result = method(example)
    ok = str(result) == expected
    (pgreen if ok else pred)(
        f"Exemple : {result} (attendu : {expected}) {'OK' if ok else 'KO'}"
    )
    if not ok:
        return

    answer = method(klass())
    print(f"Réponse : {answer}")
    if submit:
        klass().submit(part, answer)


class Cell:
    def __init__(self, x, y, value=None):
        self.x = x
        self.y = y
        self.value = value
        self.adjacents = []

    def set_adjacents(self, cells, diag=False):
        adjacents = [
            (-1, 0),  # gauche
            (1, 0),  # droite
            (0, -1),  # haut
            (0, 1),  # bas
        ]
        if diag:
            adjacents += [
                (-1, -1),  # gauche / haut
                (-1, 1),  # gauche / bas
                (1, -1),  # droite / haut
                (1, 1),  # droite / bas
            ]
        for i, j in adjacents:
            pos = (self.x + i, self.y + j)
            if pos in cells:
                self.adjacents.append(cells[pos])

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f"({self.x},{self.y})"
