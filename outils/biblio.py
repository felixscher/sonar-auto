"""Bibliothèque de photos et vidéos déjà validées par Felix (vraies photos des lieux, vidéos gyrophares, feu…).
  python outils/biblio.py liste <dijon|lyon>
  python outils/biblio.py prends <dossier> <id>"""
import json, os, shutil, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = json.load(open(f"{R}/bibliotheque/index.json", encoding="utf-8"))
if sys.argv[1] == "liste":
    for b in L:
        if b["ville"] in (sys.argv[2], "commun"):
            kind = f"VIDÉO {b['seq']['n']} images" if "seq" in b else "photo"
            print(f"{b['id']} | {b['ville']} | {kind} | {','.join(b['themes'])} | crédit : {b['credit']}")
else:
    D, i = sys.argv[2], sys.argv[3]
    b = next(x for x in L if x["id"] == i)
    src = f"{R}/bibliotheque/{b['ville']}/{i}"
    if "seq" in b:
        shutil.copytree(src, f"{D}/{i}", dirs_exist_ok=True)
        print(json.dumps({"seq": {"dossier": i, "n": b["seq"]["n"], "fps": b["seq"]["fps"], "boucle": True}, "credit": b["credit"]}, ensure_ascii=False))
    else:
        os.makedirs(f"{D}/photos", exist_ok=True)
        shutil.copy(src + ".jpg", f"{D}/photos/{i}.jpg")
        print(json.dumps({"photo": i, "credit": b["credit"]}, ensure_ascii=False))
