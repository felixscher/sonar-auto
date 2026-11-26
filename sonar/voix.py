"""Voix : elias (ElevenLabs) tant que le quota du forfait le permet, sinon voix gratuite Microsoft.
Plafond en dur : on lit le compteur officiel d'ElevenLabs AVANT chaque génération (compteur commun à tout le compte)."""
import asyncio, base64, json, os
from .commun import http

PLAFOND_ABSOLU = 40000  # forfait Starter : impossible à relever depuis reglages.yml


def _eleven_restant(cle):
    d = json.loads(http("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": cle}))
    limite = min(int(d["character_limit"]), PLAFOND_ABSOLU)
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
    cle = os.environ.get("ELEVENLABS_API_KEY")
    if not cle:
        raise RuntimeError("clé ElevenLabs absente")
    reste = _eleven_restant(cle)
    if reste - len(texte) <= cfg["voix"]["marge"]:
        raise RuntimeError(f"quota ElevenLabs presque épuisé ({reste} caractères restants) : vidéo non fabriquée")
    _eleven(cfg, cle, texte, dossier)
    return "elias"
