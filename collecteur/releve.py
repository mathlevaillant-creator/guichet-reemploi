"""Relève les catalogues en ligne des plateformes de réemploi.

Écrit un fichier par page relevée dans le dossier donné, au format {"rawHtml": "<contenu>"},
lu ensuite par normalize.py.

Usage : python collecteur/releve.py brut/
"""
import json
import os
import sys
import time
import urllib.request

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (compatible; guichet-reemploi/1.0; +https://github.com/)"


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"  essai {i + 1} échoué pour {url} : {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"Impossible de lire {url}")


def save(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"rawHtml": text}, f, ensure_ascii=False)


def shopify(prefix, base, max_pages=60):
    """Parcourt /products.json page par page jusqu'à une page vide."""
    for n in range(1, max_pages + 1):
        txt = get(f"{base}/products.json?limit=250&page={n}")
        nb = len(json.loads(txt)["products"])
        print(f"{prefix} page {n} : {nb} produits")
        if nb == 0:
            break
        save(f"{prefix}_{n}.json", txt)
        time.sleep(1)


print("Articonnex")
shopify("arti", "https://articonnex.com")

print("Backacia")
shopify("back", "https://backacia.com")

print("Minéka")
save("mineka.json", get("https://erp.mineka.fr/shop?ppg=1000"))
for n in range(2, 6):
    txt = get(f"https://erp.mineka.fr/shop/page/{n}?ppg=1000")
    if "/shop/" not in txt or 'itemprop="name"' not in txt:
        break
    save(f"mineka_{n}.json", txt)

print("Eco'Mat38")
save("ecomat_all.json", get("https://www.ecomat38.com/catalogue?page=10"))

print("RésoHabitat")
api = "https://catalogue.resohabitat.fr/dolibarr/custom/workbench/catalogue/public/api.php"
items, offset = [], 0
while True:
    d = json.loads(get(f"{api}?offset={offset}&limit=120"))
    items += d.get("items", [])
    offset += len(d.get("items", []))
    if not (d.get("meta") or {}).get("has_more") or not d.get("items"):
        break
save("reso_api.json", json.dumps({"status": "success", "items": items}, ensure_ascii=False))
print(f"RésoHabitat : {len(items)} articles")
