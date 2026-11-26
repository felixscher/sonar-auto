"""Wikimedia Commons (licences libres seulement).
  python outils/commons.py cherche "Hôtel de ville de Dijon"
  python outils/commons.py prends <dossier> <nom-court> "Fichier exact.jpg"   → <dossier>/photos/<nom-court>.jpg"""
import json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sonar.commun import http

API = "https://commons.wikimedia.org/w/api.php"


def api(**p):
    p["format"] = "json"
    for e in range(5):
        try:
            return json.loads(http(API + "?" + urllib.parse.urlencode(p), timeout=30))
        except Exception as x:  # noqa: BLE001
            if "429" not in str(x) or e == 4:
                raise
            time.sleep(6 * (e + 1))


def info(p):
    i = (p.get("imageinfo") or [{}])[0]
    m = i.get("extmetadata", {})
    lic = re.sub(r"<[^>]+>", "", m.get("LicenseShortName", {}).get("value", "?"))
    art = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "auteur inconnu")).strip()[:40]
    return i, lic, art


if sys.argv[1] == "cherche":
    d = api(action="query", generator="search", gsrsearch=sys.argv[2], gsrnamespace=6, gsrlimit=15, prop="imageinfo", iiprop="size|extmetadata")
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        i, lic, art = info(p)
        ok = re.search(r"CC0|CC BY|Public domain", lic, re.I) and "NC" not in lic and "ND" not in lic
        if ok:
            print(f"{p['title'][5:]} | {i.get('width')}x{i.get('height')} | {lic} | {art}")
elif sys.argv[1] == "prends":
    D, nom, titre = sys.argv[2:5]
    os.makedirs(f"{D}/photos", exist_ok=True)
    p = list(api(action="query", titles="File:" + titre, prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=1280)["query"]["pages"].values())[0]
    i, lic, art = info(p)
    if not re.search(r"CC0|CC BY|Public domain", lic, re.I) or "NC" in lic or "ND" in lic:
        sys.exit(f"REFUSÉ : licence {lic}")
    for e in range(5):
        try:
            data = http(i["thumburl"], timeout=60); break
        except Exception as x:  # noqa: BLE001
            if "429" not in str(x) or e == 4: raise
            time.sleep(6 * (e + 1))
    open(f"{D}/photos/{nom}.jpg", "wb").write(data)
    print(f'crédit : "Photo {art} · {lic}"  (préfixer « Illustration · » si ce n\'est pas le lieu/moment exact)')
