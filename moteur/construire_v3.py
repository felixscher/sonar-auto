# Sonar · formule v3 « 1 sujet = 1 vidéo » (2026-11-13)
# Voix en UNE prise (ElevenLabs, alignement caractère), blancs resserrés, bruitages réels, data.js pour gabarit-v3.html
# Usage : python3 construire_v3.py <dossier>   (attend sujet.json, texte.txt, son/<prise>.mp3 + .json)
import json, os, sys, subprocess, wave, array, shutil
from timeline import timeline

D = os.path.abspath(sys.argv[1]); os.chdir(D)
S = json.load(open("sujet.json")); TXT = open(S["texte"]).read().split()
GAB = S.get("gabarit", "gabarit-v3.html")
AL = json.load(open(S["prise"] + ".json"))
SONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons")
SR = 48000

def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)

# 1. mots + temps à partir de l'alignement caractère
ch, st, en = AL["characters"], AL["character_start_times_seconds"], AL["character_end_times_seconds"]
mots, i = [], 0
for tok in TXT:
    while i < len(ch) and ch[i].isspace(): i += 1
    j = i + len(tok); idx = [k for k in range(i, min(j, len(ch))) if ch[k].isalnum()]
    if not idx: mots[-1][0] += " " + tok; i = j; continue  # ponctuation isolée (« ? », « : ») collée au mot d'avant
    mots.append([tok, st[idx[0]], en[idx[-1]]]); i = j

# 2. resserrer les blancs (le blanc tue la rétention) : on retire le milieu des pauses trop longues
ff("-i", S["prise"] + ".mp3", "-ar", str(SR), "-ac", "1", "son/_brut.wav")
w = wave.open("son/_brut.wav"); a = array.array("h", w.readframes(w.getnframes())); w.close()
PIC = max(1, max(abs(x) for x in a)); FEN = int(0.01 * SR)
def fort(t):  # le son est-il encore audible autour de t ? (fenêtre 10 ms, seuil -38 dB sous le pic)
    i0 = int(t * SR); seg = a[i0:i0 + FEN]
    return bool(seg) and (sum(x * x for x in seg) / len(seg)) ** 0.5 > PIC * 0.0126
def fin_reelle(e, s):  # l'alignement ElevenLabs finit souvent trop tôt (mots criés, « ! ») : on suit le son
    t = e
    while t < s - 0.02 and (fort(t) or fort(t + 0.01) or fort(t + 0.02)): t += 0.01
    return min(t + 0.03, s)
def debut_reel(e, s):  # idem pour l'attaque du mot suivant
    t = s
    while t > e + 0.02 and (fort(t - 0.01) or fort(t - 0.02)): t -= 0.01
    return max(t - 0.02, e)
garde, debut = [], max(0, mots[0][1] - 0.03)
for k in range(len(mots) - 1):
    e, s = mots[k][2], mots[k + 1][1]; cible = S["blancs"].get(str(k), S["blanc_max"])
    e, s = fin_reelle(e, s), debut_reel(e, s)
    if s - e > cible + 0.02:
        garde.append((debut, e + cible / 2)); debut = s - cible / 2
garde.append((debut, mots[-1][2] + 0.15))
def nouveau(t):  # temps original -> temps resserré
    acc = 0
    for g0, g1 in garde:
        if t <= g1: return acc + max(0, t - g0)
        acc += g1 - g0
    return acc
out = array.array("h"); F = int(0.008 * SR)
for g0, g1 in garde:
    seg = a[int(g0 * SR):int(g1 * SR)]
    for n in range(min(F, len(seg))):  # micro-fondus aux raccords
        seg[n] = int(seg[n] * n / F); seg[-1 - n] = int(seg[-1 - n] * n / F)
    out.extend(seg)
w = wave.open("son/voix.wav", "w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes()); w.close()
os.remove("son/_brut.wav")
T0 = 0.05  # la voix démarre à 0,05 s : le hook est dit dès la 1re image
mots = [[m[0], round(T0 + nouveau(m[1]), 3), round(T0 + nouveau(m[2]), 3)] for m in mots]
DUREE = round(mots[-1][2] + 0.35 + S["fondu_boucle"], 3)

# 3. mots affichés (sous-titres) : « dix-huit heures trente » -> « 18h30 », etc.
aff, k, A = [], 0, {a0: (a1, t) for a0, a1, t in S["affiche"]}
while k < len(mots):
    if k in A:
        a1, t = A[k]; aff.append([t, mots[k][1], mots[a1][2], k]); k = a1 + 1
    else:
        aff.append([mots[k][0], mots[k][1], mots[k][2], k]); k += 1

# 4. bruitages réels (BigSoundBank / Freesound, kit Atomik)
src = {"whoosh": "1796_Whoosh_4.mp3", "tap": "freesound/verre_choc/262958_Glass_Tap_wav.mp3",
       "cloche": "freesound/verre_choc/255156_Bell_ding.mp3", "riser": "bigsoundbank/souffle/1800_Whoosh_7.mp3",
       "sirene": "2029_Gendarmerie_Siren_Passage.mp3", "tir": "bigsoundbank/tir/0438_Shot_in_357_Magnum_9mm.mp3",
       "bam": "0105_Punch_1.mp3"}
USED = {x[0] for x in S["sfx"]} | ({S["lit"][0]} if S.get("lit") else set())
for n, f in src.items():
    if n not in USED: continue
    if n == "riser":  # whoosh inversé et étiré : montée de tension avant « le sapin s'allume »
        ff("-i", f"{SONS}/{f}", "-af", "areverse,atempo=0.7,afade=t=in:d=0.6,aresample=48000", "-ac", "2", f"son/{n}.wav")
    elif n == "bam":  # impact sourd « bam » : coup réel grave + queue courte
        ff("-i", f"{SONS}/{f}", "-af", "lowpass=f=900,bass=g=8:f=80,aecho=0.7:0.4:60:0.3,atrim=0:0.9,afade=t=out:st=0.5:d=0.4,aresample=48000", "-ac", "2", f"son/{n}.wav")
    elif n == "tir":  # tir lointain : filtré + écho de rue
        ff("-i", f"{SONS}/{f}", "-af", "lowpass=f=2600,aecho=0.8:0.6:120|260:0.35|0.2,aresample=48000", "-ac", "2", f"son/{n}.wav")
    else:
        ff("-i", f"{SONS}/{f}", "-ar", "48000", "-ac", "2", f"son/{n}.wav")
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))
pistes = [("son/voix.wav", T0, 1.0)]
for n, iw, dec, vol in S["sfx"]:
    t = mots[iw][1] + dec
    if n == "riser": t = mots[iw][1] - dur("son/riser.wav") + 0.05
    pistes.append((f"son/{n}.wav", t, vol))
if S.get("lit"):  # "lit": [nom, volume] : nappe en boucle sous toute la vidéo (ex. sirène lointaine)
    n, v = S["lit"]; ff("-stream_loop", "-1", "-i", f"son/{n}.wav", "-t", str(DUREE), "-af", "lowpass=f=1800,afade=t=in:d=0.4", "-ar", "48000", "-ac", "2", f"son/lit.wav")
    pistes.append(("son/lit.wav", 0, v))
ins, flt = [], []
for n, (f, t, v) in enumerate(pistes):
    ins += ["-i", f]; flt.append(f"[{n}]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(max(t, 0) * 1000)}:all=1[x{n}]")
flt.append("".join(f"[x{n}]" for n in range(len(pistes))) + f"amix=inputs={len(pistes)}:normalize=0,apad=whole_dur={DUREE},atrim=0:{DUREE},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad=whole_dur={DUREE}[o]")
ff(*ins, "-filter_complex", ";".join(flt), "-map", "[o]", "-t", str(DUREE), "son/mix.wav")

open("data.js", "w").write("const SUJET=" + json.dumps(S, ensure_ascii=False) + ";\nconst MOTS=" + json.dumps(mots, ensure_ascii=False)
                           + ";\nconst AFF=" + json.dumps(aff, ensure_ascii=False) + ";\nconst DUREE=" + str(DUREE) + ";")
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), GAB)).read()
if S.get("couleur"):  # couleur de la ville (Lyon = rose praline #E2336B) à la place du moutarde
    html = html.replace("#F2C230", S["couleur"])
open("video.html", "w").write(html)
print("durée", DUREE, "s (voix", round(mots[-1][2], 2), "s)")
for n, (m, a0, a1, k) in enumerate(aff): print(f"{k:>3} {a0:6.2f} {m}", end="  |  " if n % 4 < 3 else "\n")

with open("timeline.json", "w", encoding="utf-8") as fichier:
    json.dump(timeline(S, mots, DUREE), fichier, ensure_ascii=False, separators=(",", ":"))
