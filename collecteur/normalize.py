"""Normalise les catalogues bruts des plateformes de réemploi en un seul jeu de données.

Entrée : fichiers JSON Firecrawl dans le dossier donné (arti_*.json, back_*.json,
mineka*.json, ecomat_all.json, reso_api.json).
Sortie : data.json (articles + sources), utilisé par la page guichet unique.
"""
import glob, html, json, re, sys, unicodedata
from datetime import date

RAW = sys.argv[1]
OUT = sys.argv[2]

def raw(path):
    return json.load(open(path))["rawHtml"]

def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

# Familles (ordre = priorité). g=True : « gisement facile » du groupe.
FAMILLES = [
    ("Faux plafonds", True, r"faux[- ]?plafond|dalle[s]? de plafond|minerval|plafond suspendu|dalles? acoustiques? 60|plafond 60"),
    ("Faux planchers", True, r"plancher technique|plancher sureleve|planchers sureleves|faux[- ]?plancher|dalle[s]? de plancher|verin"),
    ("Cloisons", True, r"cloison|pannex"),
    ("Plâtrerie", False, r"platre|placo|\bba13|\bba 13|rail placo|montant m48|fourrure"),
    ("Moquette", True, r"moquette"),
    ("Parquet", True, r"parquet"),
    ("Chemins de câbles", True, r"chemin[s]? de cable|canalis|dalle[s]? marine"),
    ("Luminaires et BAES", True, r"luminaire|baes|eclairage|applique|plafonnier|spot|reglette|lampe|ampoule|projecteur|hublot|lumin|led\b|tube neon|suspension"),
    ("Sanitaires", True, r"\bwc\b|lavabo|vasque|urinoir|evier|cuvette|bidet|receveur|baignoire|douche|lave[- ]mains?|vidoir|robinet|mitigeur|sanitaire|chasse d.eau|toilette"),
    ("Sols et carrelage", False, r"carrelage|stratifie|faience|sol souple|lino|sol pvc|lame pvc|dalle de sol|plinthe|gres|revetement de sol|sols\b|terrasse"),
    ("Menuiseries", False, r"porte|fenetre|volet|chassis|portail|trappe|velux|baie|vitrage|menuiserie|huisserie|store"),
    ("Isolation", False, r"isolant|laine de|polystyrene|steico|isolation|pse|pu\b"),
    ("Bois et panneaux", False, r"planche|poutre|chevron|\bosb|contreplaque|contrecolle|panneau|bardage|liteau|tasseau|lambourde|bastaing|plan de travail|tablette|volige|traverse|bois|madrier|lambris|agglomere|mdf|medium|plateau|ossature|clin"),
    ("Quincaillerie", False, r"\bvis\b|visserie|quincaillerie|poignee|cavalier|cheville|serrure|charniere|clou|equerre|boulon|ferrure"),
    ("CVC et plomberie", False, r"radiateur|chauffe[- ]eau|ballon|ventilation|vmc|gaine|chaudiere|climatis|tuyau|siphon|raccord|plomberie|chauffage|cta|bouche|pompe|vanne|cuivre|per\b|multicouche"),
    ("Électricité", False, r"cable|prise|interrupteur|tableau|disjoncteur|goulotte|electri|armoire electrique|boitier|dcl"),
    ("Gros œuvre et couverture", False, r"brique|parpaing|beton|tuile|ardoise|bac acier|couverture|enduit|pave|bordure|pierre|moellon|crepi|mortier|ciment|zinc|gouttiere|voirie|gravier|cloture|grillage|gabion|metal|acier|ipn|structure"),
    ("Mobilier", False, r"meuble|table|chaise|armoire|bureau|caisson|etagere|vitrine|mobilier|banc|tabouret|casier|rayonnage|presentoir"),
]
FAM_RE = [(n, g, re.compile(p)) for n, g, p in FAMILLES]

def famille(title, hint=""):
    for txt in (title, hint):
        t = norm(txt or "")
        for n, g, rx in FAM_RE:
            if rx.search(t):
                return n
    return "Autres"

# Sites Articonnex (étiquettes Shopify)
ARTI_SITES = {
    "angers": ("Angers", 47.471, -0.552), "rennes": ("Rennes", 48.111, -1.680),
    "nantes": ("Nantes", 47.218, -1.554), "le-mans": ("Le Mans", 48.006, 0.199),
    "caen": ("Caen", 49.183, -0.370), "lrsy": ("La Roche-sur-Yon", 46.670, -1.426),
    "vannes": ("Vannes", 47.658, -2.760), "grandchamp": ("Grand-Champ", 47.758, -2.844),
    "sainte-luce": ("Sainte-Luce-sur-Loire", 47.250, -1.484), "orleans": ("Orléans", 47.903, 1.909),
    "saint-brieuc": ("Saint-Brieuc", 48.514, -2.765), "orvault": ("Orvault", 47.271, -1.623),
    "tours": ("Tours", 47.394, 0.685), "brest": ("Brest", 48.390, -4.486),
    "laval": ("Laval", 48.073, -0.770), "lorient": ("Lorient", 47.748, -3.370),
    "cholet": ("Cholet", 47.060, -0.879), "toulouse": ("Toulouse", 43.604, 1.444),
    "poitiers": ("Poitiers", 46.580, 0.340), "la-rochelle": ("La Rochelle", 46.160, -1.151),
    "guerande": ("Guérande", 47.328, -2.429), "saint-nazaire": ("Saint-Nazaire", 47.273, -2.214),
    "quimper": ("Quimper", 47.996, -4.102),
}

items = []
SITE_IDX = {}   # nom -> index

def site(nom, lat, lng, approx=False):
    if nom not in SITE_IDX:
        SITE_IDX[nom] = len(SITE_IDX)
        SITES.append({"n": nom, "y": round(lat, 4) if lat is not None else None,
                      "x": round(lng, 4) if lng is not None else None, "a": 1 if approx else 0})
    return SITE_IDX[nom]
SITES = []

def add(src, title, price, url, fam_hint, lieux, img=None, qte=None, etat=None):
    """lieux : liste de (nom, lat, lng, approx)"""
    title = html.unescape(re.sub(r"\s+", " ", title or "")).strip()
    if not title:
        return
    it = {"s": src, "t": title, "f": famille(title, fam_hint), "u": url,
          "w": [site(n, la, lo, ap) for (n, la, lo, ap) in lieux]}
    if price not in (None, ""):
        try:
            it["p"] = round(float(price), 2)
        except ValueError:
            pass
    # images distantes non chargées par la page (CSP) : non conservées
    if qte is not None: it["q"] = qte
    if etat: it["e"] = etat
    items.append(it)

def shopify_img(p, w=200):
    im = (p.get("images") or [{}])
    if im and im[0].get("src"):
        s = im[0]["src"]
        return re.sub(r"(\.[a-zA-Z]{3,4})(\?)", rf"_{w}x\1\2", s, count=1)
    return None

# ---------- Articonnex (Shopify) ----------
seen = set()
for f in sorted(glob.glob(f"{RAW}/arti_*.json")):
    for p in json.loads(raw(f))["products"]:
        if p["id"] in seen: continue
        seen.add(p["id"])
        if not any(v["available"] for v in p["variants"]): continue
        price = min(float(v["price"]) for v in p["variants"] if v["available"])
        tags = [t.lower() for t in p["tags"]]
        sites = [ARTI_SITES[t] for t in tags if t in ARTI_SITES]
        etat = "Déclassé / neuf" if ("declasse" in tags or "destockage" in tags or "direct usine" in tags) else ("Réemploi" if any("reemploi" in t or t.startswith("r_") for t in tags) else None)
        url = f"https://articonnex.com/products/{p['handle']}"
        hint = p.get("product_type", "") + " " + " ".join(tags)
        lieux = [(f"Articonnex {n}", la, lo, False) for (n, la, lo) in sites] or [("Articonnex (site à préciser)", None, None, False)]
        add("articonnex", p["title"], price, url, hint, lieux, shopify_img(p), etat=etat)

# ---------- Backacia (Shopify, marketplace) ----------
seen = set()
for f in sorted(glob.glob(f"{RAW}/back_*.json")):
    for p in json.loads(raw(f))["products"]:
        if p["id"] in seen: continue
        seen.add(p["id"])
        if not any(v["available"] for v in p["variants"]): continue
        price = min(float(v["price"]) for v in p["variants"] if v["available"])
        body = re.sub(r"<[^>]+>", " ", p.get("body_html") or "")
        url = f"https://backacia.com/products/{p['handle']}"
        hint = " ".join(p["tags"]) + " " + p.get("product_type", "")
        lieu, la, lo, approx = "Île-de-France (lieu exact sur l'annonce)", 48.857, 2.352, True
        if re.search(r"Argenteuil", body): lieu, la, lo, approx = "Argenteuil (95)", 48.947, 2.248, False
        elif "27930" in body: lieu, la, lo, approx = "Eure (27930)", 49.03, 1.20, False
        add("backacia", p["title"], price if price > 0 else None, url, hint, [(f"Backacia · {lieu}", la, lo, approx)], shopify_img(p), etat=f"Vendeur : {p['vendor']}")

# ---------- Minéka (Odoo) ----------
seen = set()
card = re.compile(r'itemprop="name" href="(https://erp\.mineka\.fr/shop/[^"]+)" content="([^"]*)".*?<span itemprop="price"[^>]*>([\d.]+)</span>', re.S)
imgre = re.compile(r'<img src="(https://erp\.mineka\.fr/web/image/product\.template/(\d+)/image_512/[^"]+)"')
for f in sorted(glob.glob(f"{RAW}/mineka*.json")):
    h = raw(f)
    for m in card.finditer(h):
        url, title, price = m.group(1), m.group(2), m.group(3)
        url = url.split("?")[0]
        if url in seen: continue
        seen.add(url)
        pid = re.search(r"-(\d+)$", url)
        img = f"https://erp.mineka.fr/web/image/product.template/{pid.group(1)}/image_256" if pid else None
        add("mineka", title, price, url, "", [("Minéka · Villeurbanne", 45.7514, 4.9187, False)], img)

# ---------- Eco'Mat38 (Wix) ----------
h = raw(f"{RAW}/ecomat_all.json")
seen = set()
for m in re.finditer(r'\{"id":"[0-9a-f-]{36}","options".*?"urlPart":"([^"]+)".*?"name":"((?:[^"\\]|\\.)*)"', h):
    pass
# extraction robuste : on lit chaque objet produit par ses champs
for m in re.finditer(r'"price":([\d.]+),"comparePrice":[^,]*,"pricePerUnit":[^,]*,"sku":"[^"]*","isInStock":(true|false),"urlPart":"([^"]+)"[^{}]*?"name":"((?:[^"\\]|\\.)*)"', h):
    price, stock, part, name = m.groups()
    if part in seen or stock != "true": continue
    seen.add(part)
    name = json.loads(f'"{name}"')
    add("ecomat38", name, price, f"https://www.ecomat38.com/product-page/{part}", "", [("Eco'Mat38 · Saint-Appolinard (38)", 45.205, 5.317, False)])

# ---------- RésoHabitat (Dolibarr, API publique) ----------
r = json.loads(raw(f"{RAW}/reso_api.json"))
for it in r["items"]:
    loc = it.get("location") or {}
    add("resohabitat", it["label"], it.get("price_ttc"),
        "https://catalogue.resohabitat.fr/", it.get("description_short", ""),
        [(f"RésoHabitat · {loc.get('warehouse_label','')}", loc.get("latitude"), loc.get("longitude"), False)],
        f"https://catalogue.resohabitat.fr/dolibarr/custom/workbench/catalogue/public/{it['image_url']}" if it.get("has_image") else None,
        qte=it.get("stock"), etat="Neuf" if it.get("nature_is_neuf") else "Réemploi")

json.dump({"date": date.today().isoformat(), "sites": SITES, "items": items}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
from collections import Counter
print(len(items), Counter(i["s"] for i in items))
print(Counter(i["f"] for i in items).most_common())
