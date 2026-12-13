"""Refuse un relevé amputé : chaque plateforme doit avoir répondu et le total
ne doit pas avoir chuté de plus de moitié par rapport aux données publiées.

Usage : python collecteur/controle.py nouveau.json docs/data.json
"""
import json
import sys
from collections import Counter

new = json.load(open(sys.argv[1]))["items"]
try:
    old = json.load(open(sys.argv[2]))["items"]
except FileNotFoundError:
    old = []

SOURCES = ["articonnex", "backacia", "mineka", "ecomat38", "resohabitat"]
n, o = Counter(i["s"] for i in new), Counter(i["s"] for i in old)
for s in SOURCES:
    print(f"{s:12} {o.get(s, 0):5} -> {n.get(s, 0):5}")
print(f"{'total':12} {len(old):5} -> {len(new):5}")

vides = [s for s in SOURCES if n.get(s, 0) == 0]
if vides:
    sys.exit(f"Relevé refusé : aucune donnée pour {', '.join(vides)} (le site a peut-être changé).")
if old and len(new) < 0.5 * len(old):
    sys.exit("Relevé refusé : le total a baissé de plus de moitié.")
print("Relevé accepté.")
