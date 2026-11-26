"""Orchestrateur : pour chaque ville → collecte, texte (Claude), voix, images, montage, rendu, envoi au SaaS.
Usage : python -m sonar.run [--creneau midi|soir] [--ville dijon] [--essai]   (--essai = tout sauf l'envoi au SaaS)"""
import argparse, json, os, shutil, subprocess, sys, traceback
from datetime import datetime, timedelta
from .commun import RACINE, reglages, maintenant, lire_json, ecrire_json, telegram, PARIS
from .collecte import collecter
from .ecrire import ecrire
from .voix import generer
from .photos import preparer
from .monter import construire

HISTO = os.path.join(RACINE, "etat", "historique.json")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def sh(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} {cmd[1] if len(cmd) > 1 else ''} : {(r.stderr or r.stdout)[-600:]}")
    return r.stdout


def legende(cfg, ville, plan, images, voix):
    L = plan["legende"]
    credits = sorted({im["credit"].split(" · ", 1)[-1] if im["credit"].startswith("Illustration") else im["credit"]
                      for lst in images.values() for im in lst})
    lignes = [L["accroche"], ""] + [f"{i + 1}. {d}" for i, d in enumerate(L["details"])] + ["", L["question"] + " Dis-le en commentaire.", ""]
    lignes.append("Sources : " + ", ".join(sorted({a for a in plan.get("_sources", [])})) + ".")
    lignes.append("Images : " + " ; ".join(credits) + ". Images marquées « Illustration » : pas le lieu ou le moment exact.")
    lignes.append("Voix générée par IA (voix clonée)." if voix == "elias" else "Voix générée par IA.")
    lignes += ["", ville["hashtags"]]
    return "\n".join(lignes)[:2150]


def une_ville(cfg, vid, creneau, heure_pub, histo, essai):
    ville = cfg["villes"][vid]
    etiquette = cfg["format"]["etiquette_midi" if creneau == "midi" else "etiquette_soir"]
    vus = {l for h in histo for l in h.get("liens", [])}
    articles, erreurs = collecter(ville, vus)
    if erreurs:
        print("sources en panne :", erreurs)
    if len(articles) < cfg["format"]["nb_infos"]:
        raise RuntimeError(f"pas assez d'actus fraîches ({len(articles)}) ; sources : {erreurs or 'ok'}")
    n = maintenant()
    jour = f"{JOURS[n.weekday()]} {n.day} {MOIS[n.month - 1]} {n.year}, {n:%H:%M}"
    plan = ecrire(cfg, ville, etiquette, jour, articles, histo)
    liens = {i["lien"] for i in plan["infos"]}
    plan["_sources"] = [a["source"] for a in articles if a["lien"] in liens] or [s["nom"] for s in ville["sources"]]

    dossier = os.path.join(RACINE, "travail", f"{n:%Y-%m-%d}-{creneau}-{vid}")
    shutil.rmtree(dossier, ignore_errors=True)
    os.makedirs(dossier)
    utilisees = {x for h in histo[-8:] for x in h.get("photos", [])}
    parties = [("hook", plan["hook"])] + [(f"info{i}", inf) for i, inf in enumerate(plan["infos"])]
    images = preparer(vid, parties, dossier, utilisees)
    texte, sujet = construire(cfg, ville, plan, images, etiquette, sorted(set(plan["_sources"])))
    open(f"{dossier}/texte.txt", "w").write(texte)
    voix = generer(cfg, texte, dossier)
    ecrire_json(f"{dossier}/sujet.json", sujet)
    ecrire_json(f"{dossier}/plan-claude.json", plan)
    print(sh(sys.executable, os.path.join(RACINE, "moteur", "construire_v3.py"), dossier).splitlines()[0])
    mp4 = f"{dossier}/sonar-{vid}-{n:%Y-%m-%d}-{creneau}.mp4"
    sh("node", os.path.join(RACINE, "moteur", "rendu.mjs"), f"{dossier}/video.html", mp4, "--fps", "30")
    taille = os.path.getsize(mp4) / 1e6
    leg = legende(cfg, ville, plan, images, voix)
    open(f"{dossier}/legende.txt", "w").write(leg + "\n\nCOMMENTAIRE À ÉPINGLER\n" + plan.get("commentaire", ""))
    entree = {"date": f"{n:%Y-%m-%d}", "creneau": creneau, "ville": ville["nom"], "hook_type": plan.get("hook_type"),
              "sujets": [i.get("lieu", "") + " : " + i["texte"][:60] for i in plan["infos"]], "liens": sorted(liens),
              "photos": sorted({im.get("lib") for l in images.values() for im in l if im.get("lib")}), "voix": voix}
    if essai:
        print(f"[essai] {mp4} ({taille:.1f} Mo)\n{leg}")
        return entree
    url = sh("node", os.path.join(RACINE, "moteur", "envoyer.mjs"), mp4).strip().splitlines()[-1]
    resume = plan["hook"]["texte"].replace("*", "") + "\n" + "\n".join(f"• {i['texte']}" for i in plan["infos"])
    body = json.dumps({"compte": ville["compte"], "video": url, "legende": leg, "publier_a": int(heure_pub.timestamp()), "resume": resume}).encode()
    import urllib.request
    req = urllib.request.Request(os.environ.get("FELMA_SAAS_URL", "https://felma-studio.vercel.app") + "/api/sonar/auto", data=body,
                                 headers={"authorization": f"Bearer {os.environ['FELMA_SAAS_TOKEN']}", "content-type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"SaaS : {e.code} {e.read()[:300]}")
    entree["post"] = r.get("id")
    return entree


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--creneau", choices=["midi", "soir"])
    ap.add_argument("--ville")
    ap.add_argument("--essai", action="store_true")
    a = ap.parse_args()
    cfg = reglages()
    n = maintenant()
    creneau = a.creneau or ("midi" if n.hour < 14 else "soir")
    hh, mm = map(int, cfg["horaires"][creneau].split(":"))
    heure_pub = n.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if heure_pub < n + timedelta(minutes=10) and not a.essai:
        telegram(f"Sonar auto : {creneau} sauté, lancé trop tard ({n:%H:%M}).")
        return
    histo = lire_json(HISTO, [])
    villes = [a.ville] if a.ville else list(cfg["villes"])
    ok = True
    for vid in villes:
        try:
            histo.append(une_ville(cfg, vid, creneau, heure_pub, histo, a.essai))
            if not a.essai:
                ecrire_json(HISTO, histo[-200:])
        except Exception as e:  # noqa: BLE001
            ok = False
            traceback.print_exc()
            telegram(f"Sonar {cfg['villes'][vid]['nom']} ({creneau}) : échec, rien ne sera publié.\n{e}"[:1500])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
