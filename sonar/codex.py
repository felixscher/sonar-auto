"""Invocation Codex par abonnement ChatGPT, sans clé API."""
import os
from pathlib import Path
import subprocess

from .commun import RACINE


def commande(cfg, *, analyse=False, images=(), dossier=None):
    options = cfg.get("codex", {})
    modele = options.get("modele_analyse" if analyse else "modele", "gpt-6.2-sol")
    effort = options.get("effort_analyse" if analyse else "effort", "low" if analyse else "high")
    cmd = ["codex"]
    if not analyse:
        cmd.append("--search")
    cmd += ["-a", "never", "exec", "--ephemeral", "--ignore-user-config",
            "-s", "read-only" if analyse else "workspace-write", "-C", str(dossier or RACINE),
            "-m", modele, "-c", f'model_reasoning_effort="{effort}"',
            "-c", 'forced_login_method="chatgpt"', "-c", 'cli_auth_credentials_store="file"']
    if analyse:
        cmd += ["-c", 'web_search="disabled"']
    else:
        cmd += ["-c", "sandbox_workspace_write.network_access=true",
                "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true",
                "-c", "sandbox_workspace_write.exclude_slash_tmp=true"]
    for image in images:
        cmd += ["-i", str(image)]
    return [*cmd, "--", "-"]


def environnement():
    autorise = {"PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "TZ", "VIRTUAL_ENV",
                "CHROME_PATH", "TMPDIR", "SONAR_VOIX_SOCKET"}
    return {k: v for k, v in os.environ.items() if k in autorise}


def executer(cfg, consigne, *, analyse=False, images=(), dossier=None, env=None):
    if os.environ.get("SONAR_CODEX_AUTH_KO") == "1":
        raise RuntimeError("non connecté ou connexion ChatGPT expirée")
    args = commande(cfg, analyse=analyse, images=images, dossier=dossier)
    try:
        r = subprocess.run(args, input=consigne, env=env or environnement(), cwd=RACINE,
                           capture_output=True, text=True, timeout=240 if analyse else 2700)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("CLI indisponible" if isinstance(exc, OSError) else "délai Codex dépassé") from None
    if r.returncode:
        sortie = (r.stdout + r.stderr).lower()
        if not sortie or any(x in sortie for x in ("not logged in", "not authenticated", "login required", "refresh token",
                                                     "sign in again", "401 unauthorized", "missing bearer")):
            os.environ["SONAR_CODEX_AUTH_KO"] = "1"
            if fichier := os.environ.get("GITHUB_ENV"):
                with Path(fichier).open("a") as f:
                    f.write("SONAR_CODEX_AUTH_KO=1\n")
            raison = "non connecté ou connexion ChatGPT expirée"
        elif any(x in sortie for x in ("usage limit", "rate limit", "quota", "429 too many")):
            raison = "limite d’utilisation Codex atteinte"
        else:
            raison = f"CLI en échec (code {r.returncode})"
        raise RuntimeError(raison)
    return r.stdout
