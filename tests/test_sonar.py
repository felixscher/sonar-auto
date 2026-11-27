"""Tests locaux, sans compte Codex, Telegram, Meta ni ElevenLabs."""
from contextlib import nullcontext
import importlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from moteur.timeline import timeline
from sonar import codex, run
from sonar.commun import reglages
from sonar.voix import generer, maximum_texte

memoire = importlib.import_module("sonar.apprendre")


class SonarTests(unittest.TestCase):
    def test_apprentissage_avec_capture(self):
        with TemporaryDirectory() as dossier:
            racine = Path(dossier)
            capture = racine / "courbe.png"
            image = Image.new("RGB", (400, 240), "white")
            dessin = ImageDraw.Draw(image)
            dessin.line([(38, 32), (54, 43), (73, 112), (125, 149), (210, 167), (370, 186)], fill="blue", width=4)
            dessin.text((10, 10), "100%", fill="black")
            dessin.text((100, 205), "3 s : 51%", fill="black")
            image.save(capture)
            (racine / "carnet.md").write_text("# Carnet\n")
            stats = {"views": 1000, "ig_reels_avg_watch_time": 8000, "shares": 4, "comments": 6}
            anciens = {str(i): {"id": str(i), "ville": "dijon", "publie_a": i, "duree": 25,
                                "stats": stats, "retention": {"3": 48}} for i in range(1, 5)}
            (racine / "mesures.json").write_text(json.dumps({"videos": anciens}))
            archive = racine / "videos/2026-11-26-soir-dijon"
            archive.mkdir(parents=True)
            (archive / "meta.json").write_text(json.dumps({"post_id": 5, "hook_type": "choc", "types_info": ["sport"]}))
            (archive / "timeline.json").write_text(json.dumps({"duree": 25, "secondes": [
                {}, {}, {"plans": [{"photo": "photo_fixe"}], "mots": [{"mot": "Bonsoir"}]},
            ]}))
            flux = {"captures": [{"id": 123, "post_id": 5}], "annulations": [], "reels": [
                {"post_id": 5, "ville": "dijon", "publie_a": 5, "instagram_id": "99", "stats": stats},
            ]}

            def lire_api(data=None, capture=None):
                return racine.joinpath("courbe.png").read_bytes() if capture is not None else flux

            def codex_simule(cfg, prompt, *, analyse, images):
                self.assertTrue(analyse)
                with Image.open(images[0]) as png:
                    self.assertEqual(png.format, "PNG")
                self.assertIn("photo_fixe", prompt)
                return json.dumps({"retention": {"3": 51}, "chutes": [{"seconde": 2, "cause": "Photo fixe."}],
                                   "variante": "coupes_hook"})

            with (patch.object(memoire, "ETAT", racine), patch.object(memoire, "api", side_effect=lire_api),
                  patch.object(memoire, "executer", side_effect=codex_simule), patch.object(memoire, "telegram") as tg):
                memoire.apprendre(reglages())
                carnet = (racine / "carnet.md").read_text()
                self.assertIn("Photo fixe", carnet)
                self.assertIn("Bonsoir", carnet)
                scores = json.loads((racine / "classement.json").read_text())["dijon"]["hooks"]["choc"]
                self.assertEqual(scores["retention_3s"]["moyenne"], 51)
                self.assertEqual(scores["interactions_1000"]["moyenne"], 10)
                self.assertEqual(scores["visionnage_relatif"]["moyenne"], .32)
                exp = json.loads((racine / "experience.json").read_text())["dijon"]
                self.assertEqual(exp["statut"], "active")
                self.assertEqual(len(exp["reference_ids"]), 5)
                self.assertEqual(json.loads((archive / "meta.json").read_text())["instagram_id"], "99")
                self.assertIn("Annuler ce changement", str(tg.call_args))
                memoire.apprendre(reglages())
                self.assertEqual(carnet, (racine / "carnet.md").read_text())
                tg.assert_called_once()
                flux["annulations"] = [{"id": exp["id"], "experience_id": exp["id"], "ville": "dijon"}]
                memoire.apprendre(reglages())
                self.assertIsNone(memoire.experience_active("dijon"))

    def test_agent_commande_codex(self):
        with TemporaryDirectory() as dossier:
            travail = Path(dossier, "video")
            travail.mkdir()
            (travail / "ABANDON.txt").touch()
            with (patch.object(run, "RACINE", dossier), patch.object(codex.subprocess, "run") as cli,
                  patch.object(run, "courtier", return_value=nullcontext("/tmp/voix-test.sock")),
                  patch.dict("os.environ", {"OPENAI_API_KEY": "factice", "FELMA_SAAS_TOKEN": "factice",
                                             "SONAR_TELEGRAM_TOKEN": "factice", "ELEVENLABS_API_KEY": "factice",
                                             "SONAR_CODEX_AUTH_KO": "0"})):
                cli.return_value = subprocess.CompletedProcess([], 0, "", "")
                run.agent(reglages(), "video")
            cmd = cli.call_args.args[0]
            self.assertEqual(cmd[:5], ["codex", "--search", "-a", "never", "exec"])
            self.assertIn("gpt-6.2-sol", cmd)
            self.assertIn('model_reasoning_effort="high"', cmd)
            self.assertIn("workspace-write", cmd)
            self.assertIn("sandbox_workspace_write.network_access=true", cmd)
            self.assertEqual(cmd[cmd.index("-C") + 1], str(travail))
            self.assertIn("view_image", cli.call_args.kwargs["input"])
            self.assertFalse(any(key.endswith(("_TOKEN", "_API_KEY")) for key in cli.call_args.kwargs["env"]))
            analyse = codex.commande(reglages(), analyse=True, images=["1.jpg", "2.jpg"])
            self.assertEqual(analyse[-6:], ["-i", "1.jpg", "-i", "2.jpg", "--", "-"])
            self.assertIn("read-only", analyse)

    def test_experience_evalue_les_trois_premiers_reels(self):
        experience = {"id": "essai", "statut": "active", "variante": "question", "reference": .8}
        for retention, statut in ((60, "gardee"), (40, "rejetee")):
            videos = {str(i): {"id": str(i), "ville": "lyon", "publie_a": i, "experience_id": "essai",
                                "duree": 25, "stats": {"ig_reels_avg_watch_time": 7500}, "retention": {"3": retention}}
                      for i in range(1, 4)}
            avant, action = memoire.actualiser_experience(experience, dict(list(videos.items())[:2]), "lyon", None, "2026-11-27")
            self.assertEqual(avant["statut"], "active")
            self.assertIsNone(action)
            apres, action = memoire.actualiser_experience(experience, videos, "lyon", None, "2026-11-27")
            self.assertEqual(apres["statut"], statut)
            self.assertIsNotNone(action)

    def test_budget_borne_avant_requete(self):
        cfg = reglages()
        cfg["caracteres_max"] = 100_000
        self.assertEqual(maximum_texte(cfg), 38000 // 62)
        cfg["voix"]["quota_mensuel"] = 30000
        self.assertEqual(maximum_texte(cfg), 28000 // 62)
        with TemporaryDirectory() as tmp, patch.dict("os.environ", {"ELEVENLABS_API_KEY": "factice"}):
            with patch("sonar.voix.http") as http, self.assertRaises(RuntimeError):
                generer(cfg, "x" * 452, tmp)
            http.assert_not_called()

    def test_timeline_multi_plan_et_boucle(self):
        sujet = {"fondu_boucle": .5, "plans": [{"des": 0, "photo": "a"}, {"des": 1, "photo": "b", "credit": "Sonar"}],
                 "motions": [{"type": "logo", "de": 1, "a": None}], "blocs": {"hook": 0, "logo": 1}}
        resultat = timeline(sujet, [["Stop", .05, .3], ["Sonar", .48, 1.2]], 2)
        premiere, seconde = resultat["secondes"]
        self.assertEqual([p["photo"] for p in premiere["plans"]], ["a", "b"])
        self.assertEqual(premiere["motions"][0]["type"], "logo")
        self.assertEqual(seconde["mots"][0]["mot"], "Sonar")
        self.assertEqual(seconde["plans"][-1]["photo"], "a")


if __name__ == "__main__":
    unittest.main()
