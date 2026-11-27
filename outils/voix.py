"""Demande une prise elias au processus Sonar, ou la génère en usage manuel."""
import os
from pathlib import Path
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sonar.commun import reglages
from sonar.voix import prise

if chemin := os.environ.get("SONAR_VOIX_SOCKET"):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(210)
        client.connect(chemin)
        with client.makefile() as reponse:
            message = reponse.read()
else:
    try:
        message = prise(reglages(), Path(sys.argv[1]))
    except RuntimeError as exc:
        sys.exit(f"REFUSÉ : {exc}")
print(message)
sys.exit(0 if message.startswith("ok :") else 1)
