"""Le processus de fabrication demande une prise sans recevoir la clé ElevenLabs."""
from contextlib import contextmanager
import os
from pathlib import Path
import socketserver
import tempfile
import threading

from .voix import prise


@contextmanager
def courtier(cfg, dossier):
    compteur = [0]

    class Demande(socketserver.BaseRequestHandler):
        def handle(self):
            try:
                reponse = prise(cfg, Path(dossier), compteur)
            except RuntimeError as exc:
                reponse = f"REFUSÉ : {exc}"
            except Exception:
                reponse = "REFUSÉ : échec de la génération vocale."
            self.request.sendall(reponse.encode())

    with tempfile.TemporaryDirectory(prefix="sonar-voix-") as tmp:
        chemin = os.path.join(tmp, "voix.sock")
        with socketserver.UnixStreamServer(chemin, Demande) as serveur:
            fil = threading.Thread(target=serveur.serve_forever, daemon=True)
            fil.start()
            try:
                yield chemin
            finally:
                serveur.shutdown()
                fil.join()
