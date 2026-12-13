"""Contrôle le nouveau relevé avant publication.

- Une plateforme qui n'a rien renvoyé garde son stock du relevé précédent ;
  elle est notée dans "retard" (date de son dernier relevé réussi) et la page
  l'affiche.
- Le relevé est refusé (rien n'est publié, GitHub envoie un e-mail) si plus de
  deux plateformes sont muettes ou si le total chute de plus de moitié.

Usage : python collecteur/controle.py nouveau.json docs/data.json
Réécrit nouveau.json avec les stocks repris.
"""
import json
import sys
from collections import Counter

SOURCES = ["articonnex", "backacia", "mineka", "ecomat38", "resohabitat"]

path_new, path_old = sys.argv[1], sys.argv[2]
new = json.load(open(path_new))
try:
    old = json.load(open(path_old))
except FileNotFoundError:
    old = {"items": [], "sites": [], "date": None}

n = Counter(i["s"] for i in new["items"])
o = Counter(i["s"] for i in old["items"])
for s in SOURCES:
    print(f"{s:12} {o.get(s, 0):5} -> {n.get(s, 0):5}")

muettes = [s for s in SOURCES if n.get(s, 0) == 0]
if len(muettes) > 2:
    sys.exit(f"Relevé refusé : {len(muettes)} plateformes muettes ({', '.join(muettes)}).")

# Reprise du stock précédent des plateformes muettes
idx = {z["n"]: k for k, z in enumerate(new["sites"])}
retard = {}
for s in muettes:
    anciens = [i for i in old["items"] if i["s"] == s]
    if not anciens:
        continue
    retard[s] = (old.get("retard") or {}).get(s) or old.get("date")
    for it in anciens:
        w = []
        for k in it["w"]:
            z = old["sites"][k]
            if z["n"] not in idx:
                idx[z["n"]] = len(new["sites"])
                new["sites"].append(z)
            w.append(idx[z["n"]])
        new["items"].append({**it, "w": w})
    print(f"::warning::{s} n'a rien renvoyé : stock du {retard[s]} repris.")
new["retard"] = retard

total_old, total_new = len(old["items"]), len(new["items"])
print(f"{'total':12} {total_old:5} -> {total_new:5}")
if total_old and total_new < 0.5 * total_old:
    sys.exit("Relevé refusé : le total a baissé de plus de moitié.")

json.dump(new, open(path_new, "w"), ensure_ascii=False, separators=(",", ":"))
print("Relevé accepté." + (f" Plateformes reprises : {', '.join(retard)}." if retard else ""))
