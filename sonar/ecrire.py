"""Un seul appel Claude par vidéo : choix des infos + texte + plan d'images + légende, en JSON."""
import json, re, subprocess
from .commun import mots

THEMES = "police, incendie, manif, drogue, justice, mairie, bus, ecole, hopital, sport, commerce, noel, fete, ville"

SCHEMA = """{
  "hook_type": "<nom du type de hook choisi>",
  "hook": {"texte": "<hook lu à voix haute, mots forts entre *astérisques*>", "themes": ["<thème>"], "images": ["<recherche Wikimedia Commons précise>", "..."]},
  "infos": [
    {"texte": "<info lue, SANS « Un : » ni « Deux : » devant>", "lieu": "<étiquette ≤ 24 caractères>",
     "tampon": {"texte": "<≤ 22 caractères>", "mot": "<un mot exact du texte de l'info où le tampon tombe>"},
     "compteur": null | {"n": <nombre>, "label": "<≤ 20 caractères>", "mot": "<1er mot du nombre dans le texte>"},
     "themes": ["<thème>"], "images": ["<recherche Commons>", "..."], "lien": "<lien de l'article utilisé>"}
  ],
  "question": {"texte": "<question binaire lue> Dis-le en commentaire.", "q": "<≤ 20 car.>", "A": "<≤ 20 car.>", "B": "<≤ 20 car.>"},
  "affiche": [["<mots lus, ex. vingt-six janvier>", "<affichage, ex. 26 janvier>"]],
  "legende": {"accroche": "<1 phrase>", "details": ["<info 1 détaillée, faits précis, dates>", "<info 2>"], "question": "<question avec tu>"},
  "commentaire": "<commentaire à épingler>"
}"""


def prompt(cfg, ville, creneau, jour, articles, histo, retour=None):
    n = cfg["format"]["nb_infos"]
    derniers = [h["hook_type"] for h in histo if h["ville"] == ville["nom"]][-3:]
    sujets = [s for h in histo[-12:] if h["ville"] == ville["nom"] for s in h.get("sujets", [])]
    hooks = "\n".join(f"- {h['nom']} : {h['regle']}" for h in cfg["hooks"])
    arts = "\n".join(f"[{i}] ({a['source']}, {a['date']}) {a['titre']} — {a['resume']} <{a['lien']}>" for i, a in enumerate(articles))
    logo = cfg["format"]["logo"]
    p = f"""Tu écris le « {creneau} » de Sonar {ville['nom']} (média local sur Instagram, Reel vertical ~20 s, voix off criée et énergique).
Nous sommes {jour}. Publication à l'heure du {creneau.lower()}.

ARTICLES DISPONIBLES (n'utilise QUE ces faits) :
{arts}

À FAIRE :
1. Choisis les {n} infos les plus fortes pour les habitants de {ville['nom']} (impact concret, surprise, émotion). Évite ces sujets déjà traités : {sujets or 'aucun'}.
2. Choisis un type de hook DIFFÉRENT de ceux-ci (derniers utilisés) : {derniers or 'aucun'}. Types possibles :
{hooks}
3. Le texte lu = hook + « {logo} » + « Un : » info 1 + « Deux : » info 2 + question. TOTAL ≤ {cfg['caracteres_max']} caractères, espaces compris (le hook ≤ 70 caractères, chaque info ≤ 85).
   Le hook annonce l'info 1 (ou la plus forte des deux).
4. Images : pour chaque partie, 2 recherches Wikimedia Commons précises (lieu exact, bâtiment, objet : « Hôtel de ville de Dijon », « bus TCL Lyon »), et des thèmes parmi : {THEMES}.

RÈGLES D'ÉCRITURE :
{cfg['ton']}
INTERDITS :
{cfg['interdits']}

Réponds UNIQUEMENT avec ce JSON (aucun texte autour) :
{SCHEMA}"""
    if retour:
        p += f"\n\nTA RÉPONSE PRÉCÉDENTE ÉTAIT REFUSÉE : {retour}. Corrige et renvoie tout le JSON."
    return p


def texte_lu(cfg, plan):
    """Texte complet envoyé à la voix (astérisques retirés) et découpage en parties."""
    nums = ["Un :", "Deux :", "Trois :"]
    parts = [("hook", plan["hook"]["texte"].replace("*", ""))]
    if cfg["format"]["logo"]:
        parts.append(("logo", cfg["format"]["logo"]))
    for i, inf in enumerate(plan["infos"]):
        corps = re.sub(r"^\s*(un|deux|trois|1|2|3)\s*[:.)-]\s*", "", inf["texte"], flags=re.I)
        parts.append((f"info{i}", f"{nums[i]} {corps}"))
    parts.append(("question", plan["question"]["texte"]))
    return " ".join(t for _, t in parts), parts


def verifier(cfg, plan):
    _, parts = texte_lu(cfg, plan)
    total = sum(len(t) for _, t in parts) + len(parts) - 1
    if total > cfg["caracteres_max"] + 15:
        return f"texte trop long ({total} caractères, maximum {cfg['caracteres_max']})"
    if len(plan.get("infos", [])) != cfg["format"]["nb_infos"]:
        return f"il faut exactement {cfg['format']['nb_infos']} infos"
    for i, inf in enumerate(plan["infos"]):
        if len(inf.get("lieu", "")) > 26:
            return f"étiquette lieu de l'info {i + 1} trop longue"
    return None


def appeler_claude(cfg, texte):
    r = subprocess.run(["claude", "-p", "--model", cfg["claude"]["modele"], "--output-format", "text",
                        "--disallowedTools", "Bash,Edit,Write,Read,WebFetch,WebSearch,Glob,Grep,Task"],
                       input=texte, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise RuntimeError(f"Claude a échoué : {r.stderr[-500:]}")
    m = re.search(r"\{.*\}", r.stdout, re.S)
    if not m:
        raise RuntimeError(f"Réponse de Claude sans JSON : {r.stdout[:300]}")
    return json.loads(m.group(0))


def ecrire(cfg, ville, creneau, jour, articles, histo):
    retour = None
    for _ in range(3):
        plan = appeler_claude(cfg, prompt(cfg, ville, creneau, jour, articles, histo, retour))
        retour = verifier(cfg, plan)
        if not retour:
            return plan
        print("refusé :", retour)
    raise RuntimeError(f"Texte refusé 3 fois : {retour}")
