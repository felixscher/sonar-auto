"""Voix elias (ElevenLabs) pour <dossier>/texte.txt → son/prise1.mp3 + .json.
Plafonds en dur : texte ≤ caracteres_max + 30, 2 prises max par vidéo, compteur ElevenLabs lu avant chaque prise.
Usage : python outils/voix.py <dossier>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sonar.commun import reglages
from sonar.voix import generer

d = sys.argv[1]
cfg = reglages()
texte = open(f"{d}/texte.txt", encoding="utf-8").read().strip()
if len(texte) > cfg["caracteres_max"] + 30:
    sys.exit(f"REFUSÉ : texte de {len(texte)} caractères, maximum {cfg['caracteres_max']}. Raccourcis texte.txt.")
lock = f"{d}/son/.prises"
os.makedirs(f"{d}/son", exist_ok=True)
n = int(open(lock).read()) if os.path.exists(lock) else 0
if n >= 2:
    sys.exit("REFUSÉ : déjà 2 prises pour cette vidéo (budget voix). Garde la meilleure.")
generer(cfg, texte, d)
open(lock, "w").write(str(n + 1))
import json
al = json.load(open(f"{d}/son/prise1.json"))
print(f"ok : prise {n + 1}/2, {len(texte)} caractères, voix {al['character_end_times_seconds'][-1]:.1f} s")
