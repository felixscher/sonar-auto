"""Voix : elias (ElevenLabs) tant que le quota du forfait le permet, sinon voix gratuite Microsoft.
Plafond en dur : on lit le compteur officiel d'ElevenLabs AVANT chaque génération (compteur commun à tout le compte)."""
import asyncio, base64, json, os
from .commun import http

PLAFOND_ABSOLU = 40000  # forfait Starter : impossible à relever depuis reglages.yml


def _eleven_restant(cle, plafond):
    d = json.loads(http("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": cle}))
    limite = min(int(d["character_limit"]), plafond)
    return limite - int(d["character_count"])


def _eleven(cfg, cle, texte, dossier):
    v = cfg["voix"]
    body = {"text": texte, "model_id": "eleven_v4", "language_code": "fr",
            "voice_settings": {"stability": v["stability"], "similarity_boost": 0.8, "style": v["style"],
                               "use_speaker_boost": True, "speed": v["speed"]}}
    r = json.loads(http(f"https://api.elevenlabs.io/v1/text-to-speech/{v['elevenlabs_id']}/with-timestamps?output_format=mp3_44100_128",
                        json.dumps(body).encode(), {"xi-api-key": cle, "Content-Type": "application/json"}, timeout=180))
    open(f"{dossier}/son/prise1.mp3", "wb").write(base64.b64decode(r["audio_base64"]))
    json.dump(r["alignment"], open(f"{dossier}/son/prise1.json", "w"))


async def _edge_async(voix, texte, mp3):
    import edge_tts
    com = edge_tts.Communicate(texte, voix, rate="+12%", boundary="WordBoundary")
    bornes = []
    with open(mp3, "wb") as f:
        async for c in com.stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                bornes.append((c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7, c["text"]))
    return bornes


def _edge(cfg, texte, dossier):
    bornes = asyncio.run(_edge_async(cfg["voix"]["secours"], texte, f"{dossier}/son/prise1.mp3"))
    # Alignement caractère au format ElevenLabs, reconstruit à partir des mots.
    chars, st, en = list(texte), [0.0] * len(texte), [0.0] * len(texte)
    pos, t = 0, 0.0
    for d, f, mot in bornes:
        k = texte.find(mot, pos)
        if k < 0:
            continue
        for i in range(pos, k):
            st[i] = en[i] = t
        for i in range(k, k + len(mot)):
            st[i], en[i] = d, f
        pos, t = k + len(mot), f
    for i in range(pos, len(texte)):
        st[i] = en[i] = t
    json.dump({"characters": chars, "character_start_times_seconds": st, "character_end_times_seconds": en},
              open(f"{dossier}/son/prise1.json", "w"))


def generer(cfg, texte, dossier):
    """Toujours elias (ElevenLabs). Quota insuffisant → pas de vidéo (jamais de voix au rabais, jamais de dépassement payant)."""
    os.makedirs(f"{dossier}/son", exist_ok=True)
    if os.environ.get("SONAR_VOIX_GRATUITE") == "1":  # essais seulement (--essai --voix-gratuite) : 0 caractère ElevenLabs
        _edge(cfg, texte, dossier)
        return "edge"
    cle = os.environ.get("ELEVENLABS_API_KEY")
    if not cle:
        raise RuntimeError("clé ElevenLabs absente")
    plafond, marge = budget(cfg)
    if not texte or len(texte) > maximum_texte(cfg):
        raise RuntimeError(f"texte vide ou trop long, maximum {maximum_texte(cfg)} caractères")
    reste = _eleven_restant(cle, plafond)
    if reste - len(texte) < marge:
        raise RuntimeError(f"quota ElevenLabs presque épuisé ({reste} caractères restants) : vidéo non fabriquée")
    _eleven(cfg, cle, texte, dossier)
    return "elias"


def budget(cfg):
    return min(PLAFOND_ABSOLU, int(cfg["voix"]["quota_mensuel"])), max(2000, int(cfg["voix"]["marge"]))


def maximum_texte(cfg):
    plafond, marge = budget(cfg)
    return max(0, min(int(cfg["caracteres_max"]), (plafond - marge) // (2 * 31)))


def prise(cfg, dossier, compteur=None):
    """Réserve la prise avant l'appel, y compris si celui-ci expire."""
    for chemin in (dossier, dossier / "texte.txt", dossier / "son",
                   *(dossier / "son" / nom for nom in (".prises", "prise1.mp3", "prise1.json"))):
        if chemin.is_symlink():
            raise RuntimeError("lien symbolique interdit dans les entrées et sorties de voix")
    texte = (dossier / "texte.txt").read_text(encoding="utf-8").strip()
    if not texte or len(texte) > maximum_texte(cfg):
        raise RuntimeError(f"texte vide ou trop long, maximum {maximum_texte(cfg)} caractères")
    lock = dossier / "son" / ".prises"
    lock.parent.mkdir(exist_ok=True)
    n = compteur[0] if compteur is not None else (int(lock.read_text()) if lock.exists() else 0)
    if n >= 2:
        raise RuntimeError("déjà deux prises pour cette vidéo")
    if compteur is not None:
        compteur[0] += 1
    lock.write_text(str(n + 1))
    generer(cfg, texte, str(dossier))
    return f"ok : prise {n + 1}/2, {len(texte)} caractères"
