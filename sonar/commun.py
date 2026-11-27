"""Outils partagés : réglages, chemins, heure de Paris, Telegram, découpage des mots (identique à construire_v3)."""
import json, os, re, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARIS = ZoneInfo("Europe/Paris")
UA = {"User-Agent": "SonarAuto/1.0 (média local ; contact via Instagram)"}


def reglages():
    with open(os.path.join(RACINE, "reglages.yml"), encoding="utf-8") as fichier:
        return yaml.safe_load(fichier)


def maintenant():
    return datetime.now(PARIS)


def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8") as fichier:
            return json.load(fichier)
    except (FileNotFoundError, json.JSONDecodeError):
        return defaut


def ecrire_json(chemin, data):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(data, fichier, ensure_ascii=False, indent=1)


def http(url, data=None, headers=None, timeout=60):
    h = dict(UA, **(headers or {}))
    req = urllib.request.Request(url, data=data, headers=h)
    return urllib.request.urlopen(req, timeout=timeout).read()


def telegram(texte, boutons=None):
    """Message direct au bot Sonar (erreurs, infos). Ne lève jamais."""
    tok, chat = os.environ.get("SONAR_TELEGRAM_TOKEN"), os.environ.get("SONAR_TELEGRAM_CHAT")
    if not tok or not chat:
        print("[telegram]", texte)
        return
    payload = {"chat_id": chat, "text": texte[:3900]}
    if boutons:
        payload["reply_markup"] = boutons
    try:
        http(f"https://api.telegram.org/bot{tok}/sendMessage",
             json.dumps(payload).encode(), {"Content-Type": "application/json"})
    except Exception as e:  # noqa: BLE001
        print("[telegram] échec :", type(e).__name__)


def mots(texte):
    """Mots du texte lu, ponctuation isolée collée au mot d'avant (même règle que construire_v3.py)."""
    out = []
    for tok in texte.split():
        if not any(c.isalnum() for c in tok) and out:
            out[-1] += tok
        else:
            out.append(tok)
    return out


def norm(s):
    s = s.lower()
    for a, b in (("àâä", "a"), ("éèêë", "e"), ("îï", "i"), ("ôö", "o"), ("ùûü", "u"), ("ç", "c"), ("’", "'")):
        for c in a:
            s = s.replace(c, b)
    return re.sub(r"[^a-z0-9' -]", "", s).strip()
