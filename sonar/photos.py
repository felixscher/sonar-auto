"""Images de chaque partie : recherche Wikimedia Commons (licences libres) + bibliothèque de photos déjà validées."""
import json, os, random, re, shutil, time, urllib.parse
from .commun import http, norm, RACINE, lire_json

API = "https://commons.wikimedia.org/w/api.php"
LIB = os.path.join(RACINE, "bibliotheque")
VIDE = {"de", "la", "le", "les", "du", "des", "a", "en", "et", "d", "l", "au", "aux", "sur", "pour"}
SURS = {"police", "incendie", "manif", "justice", "mairie", "bus", "sport", "noel", "fete", "ville"}
REFUS = re.compile(r"\.(svg|pdf|tif|tiff|gif|webm|ogv)$|logo|map|carte|plan |blason|coat of arms|flag|drapeau|diagram|signature", re.I)


def _api(**p):
    p.update(format="json")
    for essai in range(4):
        try:
            return json.loads(http(API + "?" + urllib.parse.urlencode(p), timeout=30))
        except Exception as e:  # noqa: BLE001
            if "429" not in str(e) or essai == 3:
                raise
            time.sleep(6 * (essai + 1))


def _commons(requete, deja):
    d = _api(action="query", generator="search", gsrsearch=requete, gsrnamespace=6, gsrlimit=10,
             prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=1280)
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    cles = {w for w in norm(requete).split() if w not in VIDE and len(w) > 2}
    for p in pages:
        titre = p["title"]
        if titre in deja or REFUS.search(titre):
            continue
        i = (p.get("imageinfo") or [{}])[0]
        meta = i.get("extmetadata", {})
        lic = re.sub(r"<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", ""))
        if not re.search(r"CC0|CC BY|Public domain|Domaine public", lic, re.I) or "NC" in lic or "ND" in lic:
            continue
        if i.get("width", 0) < 900 or not i.get("thumburl"):
            continue
        if cles and not cles & set(norm(titre).replace("_", " ").split()):
            continue  # le titre du fichier doit partager au moins un mot avec la recherche
        auteur = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "auteur inconnu")).strip()[:40]
        return titre, i["thumburl"], f"Illustration · Photo {auteur} · {lic}"
    return None


def preparer(ville_id, parties, dossier, utilisees):
    """parties : [(nom, {"images": [...], "themes": [...]})] → {nom: [{"photo"|"seq", "credit"}]}."""
    os.makedirs(f"{dossier}/photos", exist_ok=True)
    biblio = lire_json(os.path.join(LIB, "index.json"), [])
    deja, out, n = set(), {}, 0
    for nom, spec in parties:
        liste = []
        for req in spec.get("images", [])[:2]:
            try:
                r = _commons(req, deja)
            except Exception as e:  # noqa: BLE001
                print("Commons :", e)
                r = None
            if r:
                titre, url, credit = r
                deja.add(titre)
                n += 1
                f = f"c{n}"
                try:
                    open(f"{dossier}/photos/{f}.jpg", "wb").write(http(url, timeout=60))
                    liste.append({"photo": f, "credit": credit})
                except Exception as e:  # noqa: BLE001
                    print("téléchargement :", e)
                time.sleep(2)
        themes = set(spec.get("themes", [])) & SURS  # thèmes assez génériques pour une photo d'illustration
        cand = [b for b in biblio if b["ville"] in (ville_id, "commun") and themes & set(b["themes"])]
        cand += [b for b in biblio if b["ville"] == ville_id and "ville" in b["themes"]]
        random.shuffle(cand)
        cand.sort(key=lambda b: (b["id"] in utilisees, "seq" not in b))  # vidéos d'abord, puis le moins vu
        for b in cand:
            if len(liste) >= 3:
                break
            if any(x.get("lib") == b["id"] for x in liste):
                continue
            src = os.path.join(LIB, b["ville"], b["id"])
            if "seq" in b:
                shutil.copytree(src, f"{dossier}/{b['id']}", dirs_exist_ok=True)
                liste.insert(0, {"seq": {"dossier": b["id"], "n": b["seq"]["n"], "fps": b["seq"]["fps"], "boucle": True},
                                 "credit": b["credit"], "lib": b["id"]})
            else:
                shutil.copy(src + ".jpg", f"{dossier}/photos/{b['id']}.jpg")
                liste.append({"photo": b["id"], "credit": b["credit"], "lib": b["id"]})
            utilisees.add(b["id"])
        out[nom] = liste
    return out
