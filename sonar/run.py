"""Orchestrateur : pour chaque ville, Claude (agent) choisit, écrit, monte et vérifie la vidéo dans travail/<id>/,
puis le système fait le rendu 60 i/s et l'envoie au SaaS (Telegram + publication à l'heure).
Usage : python -m sonar.run [--creneau midi|soir] [--ville dijon] [--essai]   (--essai = tout sauf l'envoi au SaaS)"""
import argparse, json, os, shutil, subprocess, sys, traceback, urllib.request, urllib.error
from datetime import timedelta
from .commun import RACINE, reglages, maintenant, lire_json, ecrire_json, telegram
from .collecte import collecter

HISTO = os.path.join(RACINE, "etat", "historique.json")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
OUTILS = ["Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch",
          "Bash(python outils/voix.py:*)", "Bash(python outils/commons.py:*)", "Bash(python outils/biblio.py:*)",
          "Bash(python outils/planche.py:*)", "Bash(python moteur/construire_v3.py:*)", "Bash(node outils/captures.mjs:*)",
          "Bash(ls:*)", "Bash(cat:*)"]


def sh(*cmd, cwd=RACINE, env=None, timeout=3600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f"{os.path.basename(cmd[0])} {cmd[1] if len(cmd) > 1 else ''} : {(r.stderr or r.stdout)[-800:]}")
    return r.stdout


def agent(cfg, rel):
    # Claude ne voit ni la clé du SaaS ni celle du bot : il ne peut rien publier lui-même.
    env = {k: v for k, v in os.environ.items() if k not in ("FELMA_SAAS_TOKEN", "SONAR_TELEGRAM_TOKEN")}
    consigne = (f"Lis BRIEF.md puis exécute la mission décrite dans {rel}/mission.json. "
                f"Ton dossier de travail est {rel} (chemins relatifs à la racine du dépôt). "
                "Réglages : reglages.yml. Exemples validés : exemples/. Termine quand texte.txt, son/, sujet.json, "
                "video.html, legende.txt et meta.json sont prêts et vérifiés (ou ABANDON.txt).")
    r = subprocess.run(["claude", "-p", consigne, "--model", cfg["claude"]["modele"],
                        "--max-turns", str(cfg["claude"].get("tours_max", 120)), "--allowedTools", *OUTILS],
                       cwd=RACINE, env=env, capture_output=True, text=True, timeout=3000)
    open(os.path.join(RACINE, rel, "agent.log"), "w").write(r.stdout + "\n---\n" + r.stderr)
    if r.returncode:
        raise RuntimeError(f"Claude s'est arrêté : {(r.stderr or r.stdout)[-500:]}")


def une_ville(cfg, vid, creneau, heure_pub, histo, essai):
    ville = cfg["villes"][vid]
    etiquette = cfg["format"]["etiquette_midi" if creneau == "midi" else "etiquette_soir"]
    articles, erreurs = collecter(ville, {l for h in histo for l in h.get("liens", [])})
    if len(articles) < cfg["format"]["nb_infos"]:
        raise RuntimeError(f"pas assez d'actus fraîches ({len(articles)}) ; sources en panne : {erreurs or 'aucune'}")
    n = maintenant()
    rel = f"travail/{n:%Y-%m-%d}-{creneau}-{vid}"
    dossier = os.path.join(RACINE, rel)
    shutil.rmtree(dossier, ignore_errors=True)
    os.makedirs(dossier)
    passe = [h for h in histo if h["ville"] == ville["nom"]][-10:]
    ecrire_json(f"{dossier}/mission.json", {
        "ville": vid, "nom": ville["nom"], "compte": ville["compte"], "couleur": ville["couleur"], "hashtags": ville["hashtags"],
        "creneau": etiquette, "maintenant": f"{JOURS[n.weekday()]} {n.day} {MOIS[n.month - 1]} {n.year}, {n:%H:%M}",
        "publication": f"{JOURS[heure_pub.weekday()]} à {heure_pub:%H:%M}",
        "derniers_hooks": [h.get("hook_type") for h in passe][-3:],
        "sujets_deja_faits": [s for h in passe for s in h.get("sujets", [])],
        "photos_deja_vues": sorted({p for h in histo[-6:] for p in h.get("photos", [])}),
        "articles": articles, "sources_en_panne": erreurs})
    agent(cfg, rel)
    if os.path.exists(f"{dossier}/ABANDON.txt"):
        raise RuntimeError("Claude a renoncé : " + open(f"{dossier}/ABANDON.txt").read()[:400])
    for f in ("texte.txt", "sujet.json", "legende.txt", "meta.json", "son/prise1.mp3"):
        if not os.path.exists(f"{dossier}/{f}"):
            raise RuntimeError(f"livrable manquant : {f}")
    meta = lire_json(f"{dossier}/meta.json", {})
    sh(sys.executable, os.path.join(RACINE, "moteur", "construire_v3.py"), dossier)
    mp4 = f"{dossier}/sonar-{vid}-{n:%Y-%m-%d}-{creneau}.mp4"
    sh("node", os.path.join(RACINE, "moteur", "rendu.mjs"), f"{dossier}/video.html", mp4, "--fps", "60")
    leg = open(f"{dossier}/legende.txt", encoding="utf-8").read().strip()[:2150]
    entree = {"date": f"{n:%Y-%m-%d}", "creneau": creneau, "ville": ville["nom"], "hook_type": meta.get("hook_type"),
              "sujets": meta.get("sujets", []), "liens": meta.get("liens", []), "photos": meta.get("photos", [])}
    if essai:
        print(f"[essai] {mp4} ({os.path.getsize(mp4) / 1e6:.1f} Mo)\n{leg}")
        return entree
    url = sh("node", os.path.join(RACINE, "moteur", "envoyer.mjs"), mp4).strip().splitlines()[-1]
    body = json.dumps({"compte": ville["compte"], "video": url, "legende": leg, "publier_a": int(heure_pub.timestamp()),
                       "resume": meta.get("resume", "")}).encode()
    req = urllib.request.Request(os.environ.get("FELMA_SAAS_URL", "https://felma-studio.vercel.app") + "/api/sonar/auto", data=body,
                                 headers={"authorization": f"Bearer {os.environ['FELMA_SAAS_TOKEN']}", "content-type": "application/json"})
    try:
        entree["post"] = json.loads(urllib.request.urlopen(req, timeout=60).read()).get("id")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"SaaS : {e.code} {e.read()[:300]}")
    if meta.get("commentaire"):
        telegram(f"Commentaire à épingler ({ville['nom']}) :\n{meta['commentaire']}")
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
    if heure_pub < n + timedelta(minutes=15):
        if not a.essai:
            telegram(f"Sonar auto : {creneau} sauté, lancé trop tard ({n:%H:%M}).")
            return
        heure_pub = n + timedelta(hours=2)
    histo = lire_json(HISTO, [])
    ok = True
    for vid in ([a.ville] if a.ville else list(cfg["villes"])):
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
