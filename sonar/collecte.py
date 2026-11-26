"""Collecte des actus d'une ville (RSS), sans IA : titres + résumés récents, déjà-traités exclus."""
import html, re, xml.etree.ElementTree as ET
from datetime import timedelta
from email.utils import parsedate_to_datetime
from datetime import datetime
from .commun import http, maintenant, PARIS


def _texte(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def _date(s):
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=PARIS)


def collecter(ville, deja_vus, heures=36, maxi=40):
    limite = maintenant() - timedelta(hours=heures)
    items, erreurs = [], []
    for src in ville["sources"]:
        try:
            racine = ET.fromstring(http(src["rss"], timeout=30))
        except Exception as e:  # noqa: BLE001
            erreurs.append(f"{src['nom']} : {e}")
            continue
        filtre = [f.lower() for f in src.get("filtre", [])]
        for it in racine.iter("item"):
            titre = _texte(it.findtext("title"))
            lien = (it.findtext("link") or "").strip()
            resume = _texte(it.findtext("description"))[:600]
            d = _date(it.findtext("pubDate"))
            if not titre or not lien or lien in deja_vus:
                continue
            if d and d < limite:
                continue
            if filtre and not any(f in (titre + " " + resume).lower() for f in filtre):
                continue
            items.append({"source": src["nom"], "titre": titre, "resume": resume, "lien": lien,
                          "date": d.astimezone(PARIS).strftime("%a %d/%m %H:%M") if d else "?"})
    # dédoublonnage grossier par début de titre
    vus, out = set(), []
    for it in items:
        k = it["titre"][:40].lower()
        if k not in vus:
            vus.add(k)
            out.append(it)
    return out[:maxi], erreurs
