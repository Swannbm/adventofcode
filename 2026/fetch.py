"""Télécharge un jour : énoncé (puzzle.md), input (input_a.txt) et crée code.py.

python fetch.py        jour d'aujourd'hui (en décembre)
python fetch.py 3      jour 3
python fetch.py 3 --init   crée seulement day_3/code.py (sans réseau)

À relancer après avoir validé la partie 1 sur le site pour récupérer la partie 2
(l'input n'est jamais re-téléchargé).
"""
import sys
from datetime import date

from aoc import YEAR, Puzzle

init_only = "--init" in sys.argv[1:]
args = [a for a in sys.argv[1:] if a != "--init"]
arg = args[0].strip() if args else ""
if arg:
    day = int(arg)
else:
    today = date.today()
    if (today.year, today.month) != (YEAR, 12):
        sys.exit(f"Pas en décembre {YEAR} : précise le jour, ex. `python fetch.py 3`")
    day = today.day

print(f"=== Jour {day} ===")
if init_only:
    Puzzle(day).init()
else:
    Puzzle(day).fetch()
