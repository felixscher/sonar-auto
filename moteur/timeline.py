"""Tranches d'une seconde alignées sur les temps effectivement utilisés au montage."""
from math import ceil


def timeline(sujet, mots, duree):
    fin = duree - sujet["fondu_boucle"]

    def temps(index):
        return fin if index is None or index >= len(mots) else mots[index][1] - .04

    plans = sujet["plans"]
    coupes = [temps(p["des"]) + p.get("decal", 0) if p.get("des") else 0 for p in plans] + [fin]
    plans_times = list(zip(plans, coupes, coupes[1:]))
    if plans and fin < duree:
        plans_times.append((plans[0], fin, duree))
    blocs = sorted((max(0, temps(index)), nom) for nom, index in sujet.get("blocs", {}).items())
    if not blocs:
        blocs = [(0, "hook")]
    tranches = []
    for sec in range(ceil(duree)):
        def actif(debut, stop):
            return debut < min(sec + 1, duree) and stop > sec and stop > debut

        tranches.append({
            "seconde": sec,
            "mots": [{"mot": mot, "de": a, "a": b} for mot, a, b in mots if actif(a, b)],
            "plans": [dict(de=round(a, 3), a=round(b, 3),
                           **{k: p[k] for k in ("photo", "seq", "credit") if k in p})
                      for p, a, b in plans_times if actif(a, b)],
            "motions": [{"type": m["type"], "de": round(temps(m.get("de")), 3),
                         "a": round(temps(m.get("a")), 3)}
                        for m in sujet.get("motions", []) if actif(temps(m.get("de")), temps(m.get("a")))],
            "blocs": [nom for (a, nom), (b, _) in zip(blocs, blocs[1:] + [(fin, "")]) if actif(a, b)]
                     + (["hook"] if fin < duree and actif(fin, duree) else []),
        })
    return {"duree": duree, "secondes": tranches}
