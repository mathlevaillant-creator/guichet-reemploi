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
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9",
}


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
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


def diag(name, txt):
    """Affiche de quoi comprendre une page qui ne contient pas les articles attendus."""
    title = txt[txt.find("<title>"):txt.find("</title>") + 8] if "<title>" in txt else "(pas de <title>)"
    print(f"  ATTENTION {name} : {len(txt)} caractères, {title}")
    print("  début de la page :", " ".join(txt[:400].split()))


def mineka():
    first = get("https://erp.mineka.fr/shop?ppg=1000")
    save("mineka.json", first)
    nb = first.count('itemprop="name"')
    print(f"Minéka page 1 : {nb} fiches")
    if nb == 0:
        diag("Minéka", first)
        return
    for n in range(2, 6):
        txt = get(f"https://erp.mineka.fr/shop/page/{n}?ppg=1000")
        if 'itemprop="name"' not in txt:
            break
        save(f"mineka_{n}.json", txt)


def resohabitat():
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


# Une plateforme en panne ne bloque pas les autres : controle.py reprendra
# son stock précédent et le signalera.
ETAPES = [
    ("Articonnex", lambda: shopify("arti", "https://articonnex.com")),
    ("Backacia", lambda: shopify("back", "https://backacia.com")),
    ("Minéka", mineka),
    ("Eco'Mat38", lambda: save("ecomat_all.json", get("https://www.ecomat38.com/catalogue?page=10"))),
    ("RésoHabitat", resohabitat),
]
for nom, etape in ETAPES:
    print(nom)
    try:
        etape()
    except Exception as e:  # noqa: BLE001
        print(f"  ÉCHEC {nom} : {e}")
