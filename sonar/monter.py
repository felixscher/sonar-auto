"""Transforme le plan de Claude en sujet.json pour gabarit-v4 (schéma v4 : hook kiné, logo, infos, sondage)."""
import re
from .commun import mots, norm


def _taille(ligne, maxi=200):
    n = len(re.sub(r"<[^>]+>", "", ligne))
    return max(90, min(maxi, int(1450 / max(n, 5))))


def _kine(hook_brut, i0):
    """Hook en typo cinétique : 2 à 3 mots par ligne, 2 lignes par bloc, *mots* en couleur."""
    toks = mots(hook_brut)
    lignes, cur = [], []
    for k, t in enumerate(toks):
        cur.append((k, t))
        txt = " ".join(x for _, x in cur).replace("*", "")
        fin = t.rstrip("*").endswith(("!", "?", ".", "…"))
        if len(txt) >= 11 or fin or (k == 0 and len(toks) > 3):
            lignes.append(cur)
            cur = []
    if cur:
        lignes.append(cur)

    # mots en couleur : *un mot* ou *plusieurs mots* (l'état suit les mots, même sur deux lignes)
    em, dedans = [], False
    for t in toks:
        debut = t.startswith("*")
        if debut:
            dedans = True
        em.append(dedans)
        if t.rstrip(".,!?:;…").endswith("*"):
            dedans = False

    def html(groupe):
        out = []
        for k, t in groupe:
            mot = t.replace("*", "")
            out.append(f"<em>{mot}</em>" if em[k] else mot)
        return " ".join(out).replace("</em> <em>", " ")

    blocs, k = [], 0
    while k < len(lignes):
        g = lignes[k:k + 2] if k else lignes[k:k + 2]
        de = i0 + g[0][0][0]
        a = i0 + (lignes[k + len(g)][0][0] if k + len(g) < len(lignes) else len(toks))
        ls = []
        for j, gr in enumerate(g):
            h = html(gr)
            if k == 0 and j == 0 and len(gr) == 1:
                brut = re.sub(r"<[^>]+>", "", h).upper()
                ls.append([i0 + gr[0][0], f"<em>{brut}</em>", max(110, min(240, int(1250 / max(len(brut), 4))))])
            else:
                ls.append([i0 + gr[0][0], h, _taille(h)])
        blocs.append({"de": de, "a": a, "top": 300 + 40 * (len(blocs) % 2), "lignes": ls})
        k += len(g)
    return blocs


def _cherche(toks, debut, fin, mot):
    m = norm(mot)
    for k in range(debut, fin):
        if norm(toks[k].strip(".,!?:;…")) == m:
            return k
    return debut + (fin - debut) // 2


def construire(cfg, ville, plan, images, etiquette, sources):
    from .ecrire import texte_lu
    texte, parts = texte_lu(cfg, plan)
    toks = mots(texte)
    bornes, k = {}, 0
    for nom, t in parts:
        n = len(mots(t))
        bornes[nom] = (k, k + n)
        k += n
    fin = len(toks)
    h0, h1 = bornes["hook"]
    l0, l1 = bornes.get("logo", (h1, h1))
    q0, _ = bornes["question"]
    i_infos = [bornes[f"info{i}"] for i in range(len(plan["infos"]))]

    bams, chocs, flashs = [0], [0], []
    kine = _kine(plan["hook"]["texte"], h0)
    bams += [b["de"] for b in kine[1:]]

    # Plans : coupes rapides dans le hook (2 mots), ~4 mots ailleurs ; la question reprend les images du hook.
    plans = []

    def poser(nom, a, b, pas, assombrir):
        imgs = images.get(nom) or images.get("hook") or []
        if not imgs:
            plans.append({"des": a, "z": [1, 1.06], "assombrir": assombrir})
            return
        j = 0
        for d in range(a, b, pas):
            im = imgs[j % len(imgs)]
            z0 = [1.0, 1.08, 1.15][(j // len(imgs)) % 3]
            p = {"des": d, "z": [z0, z0 + 0.12], "assombrir": assombrir, "credit": im["credit"]}
            if "seq" in im:
                p["seq"] = im["seq"]
            else:
                p["photo"] = im["photo"]
            plans.append(p)
            j += 1

    poser("hook", h0, h1, 2, 0.8)
    if l1 > l0:
        plans.append({"des": l0, "z": [1, 1.06], "assombrir": 0.62})
    for i, (a, b) in enumerate(i_infos):
        poser(f"info{i}", a, b, 4, 0.62)
    poser("hook", q0, fin, 5, 0.62)

    motions, sans_st, affiche, gyro = [], [[0, l1]], [], []
    if l1 > l0:
        motions.append({"type": "logo", "de": l0, "a": l1, "texte": "On vous explique <em>tout.</em>", "mot_t": l0 + 1})
    for i, ((a, b), inf) in enumerate(zip(i_infos, plan["infos"])):
        bams.append(a)
        chocs.append(a)
        evts = []
        if inf.get("compteur"):
            c = inf["compteur"]
            evts.append((_cherche(toks, a, b, c["mot"]), "compteur", c))
        if inf.get("tampon"):
            evts.append((_cherche(toks, a, b, inf["tampon"]["mot"]), "tampon", inf["tampon"]))
        evts.sort(key=lambda e: e[0])
        premier = evts[0][0] if evts else b
        motions.append({"type": "lieu", "de": a, "a": max(a + 1, premier), "y": 430,
                        "date": f"{i + 1}/{len(i_infos)}", "lieu": inf.get("lieu", "")[:26]})
        for j, (m, typ, e) in enumerate(evts):
            jusqu = evts[j + 1][0] if j + 1 < len(evts) else b
            bams.append(m)
            if typ == "compteur":
                motions.append({"type": "compteur", "de": m, "a": max(m + 1, jusqu), "y": 820, "n": e["n"], "label": e["label"][:22]})
                sans_st.append([m, min(m + 2, b - 1)])
            else:
                t = e["texte"][:24]
                motions.append({"type": "tampon", "de": m, "a": max(m + 1, jusqu), "texte": t, "y": 1000,
                                "rot": -6 if j % 2 == 0 else -4, "taille": max(80, min(170, int(1700 / max(len(t), 6)))),
                                **({"style": "jaune"} if (i + j) % 2 else {})})
        if "police" in inf.get("themes", []):
            gyro.append([a, b, 0.6])
    if "police" in plan["hook"].get("themes", []):
        gyro.append([h0, h1, 0.8])

    nq = fin - q0
    dis = next((k for k in range(q0, fin) if norm(toks[k]).startswith("dis-le")), fin - 3)
    motions.append({"type": "sondage", "de": q0, "a": None, "q": plan["question"]["q"][:26],
                    "A": plan["question"]["A"][:24], "B": plan["question"]["B"][:24], "cta": "Dis-le en commentaire",
                    "mot_a": q0 + max(1, nq // 3), "mot_b": max(q0 + 2, dis - 1), "mot_c": dis})
    sans_st.append([q0, None])
    bams.append(q0)

    for lu, vu in plan.get("affiche", []):
        cible = [norm(w) for w in mots(lu)]
        for s in range(l1, q0 - len(cible) + 1):
            if [norm(toks[s + x].strip(".,!?:;…")) for x in range(len(cible))] == cible:
                fin_tok = toks[s + len(cible) - 1]
                ponct = re.search(r"[.,!?:;…]+$", fin_tok)
                affiche.append([s, s + len(cible) - 1, vu + (ponct.group(0) if ponct else "")])
                break

    bams = sorted(set(b for b in bams if b < fin))
    sfx = [["bam", b, 0.0, 0.4] for b in bams]
    flashs = [[b, 0.5] for b in bams]
    if l1 > l0:
        sfx += [["whoosh", l0, -0.2, 0.25], ["bam", l0, 0.0, 0.5]]
        flashs.append([l0, 0.9])
        chocs.append(l0)
    return texte, {
        "titre": f"Sonar {ville['nom']} · {etiquette}",
        "gabarit": "gabarit-v4.html", "couleur": ville["couleur"],
        "prise": "son/prise1", "texte": "texte.txt", "blanc_max": 0.2,
        "blancs": {"0": 0.08, str(h1 - 1): 0.15, str(l1 - 1): 0.15},
        "affiche": affiche, "sfx": sfx, "flashs": flashs, "secousses": [[c, 9] for c in sorted(set(chocs))],
        "fondu_boucle": 0.5, "chip": f"{etiquette} · {ville['nom']}", "chip_de": l1,
        "source": " · ".join(sources)[:60], "source_de": l1, "source_a": min(l1 + 8, fin),
        "sans_st": sans_st, "gyro": gyro, "kine": kine, "plans": plans, "motions": motions,
    }
