"""Lanceur de Cadence.

Compilé en `Cadence.exe` (voir `build-exe.py`), il se place à côté de `app.py` :
un double-clic trouve les interpréteurs Python, vérifie FFmpeg, démarre les deux
services locaux (Cadence et YouTube Automate) puis ouvre la page de choix dans
le navigateur. La fenêtre noire qui reste ouverte EST l'application : la fermer
arrête les deux services.

Les deux projets n'ont pas les mêmes dépendances (Flask d'un côté, FastAPI de
l'autre) et vivent souvent sur des Python différents : chaque service reçoit
donc son propre interpréteur.

Variables d'environnement (toutes optionnelles) :
  CADENCE_YT_DIR    dossier de YouTube Automate (sinon détecté automatiquement)
  CADENCE_PORT      port de Cadence           (défaut 7860)
  CADENCE_YT_PORT   port de YouTube Automate  (défaut 8787)
  CADENCE_NO_YT     ne démarre que Cadence
  CADENCE_NO_BROWSER  n'ouvre pas le navigateur au démarrage
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "Cadence"
TITLE = "Cadence - Lanceur"
HOST = "127.0.0.1"
CADENCE_PORT = int(os.environ.get("CADENCE_PORT", "7860"))
YT_PORT = int(os.environ.get("CADENCE_YT_PORT", "8787"))

# Modules indispensables à chaque service, utilisés pour choisir son Python.
CADENCE_MODULES = ("flask",)
YT_MODULES = ("fastapi", "uvicorn", "multipart", "googleapiclient", "google_auth_oauthlib")

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def app_dir() -> Path:
    """Dossier contenant app.py (à côté de l'exe, ou du script en développement)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def youtube_dir(root: Path) -> Path | None:
    """Dossier de YouTube Automate : variable d'environnement, maison, ou voisin."""
    candidates: list[Path] = []
    configured = os.environ.get("CADENCE_YT_DIR", "").strip().strip('"')
    if configured:
        candidates.append(Path(configured))
    home = os.environ.get("USERPROFILE", "")
    if home:
        candidates.append(Path(home) / "Youtube_Automate")
    candidates.append(root.parent / "Youtube_Automate")
    for candidate in candidates:
        if (candidate / "app.py").exists():
            return candidate
    return None


def python_candidates(root: Path) -> list[list[str]]:
    """Interpréteurs à essayer, du plus probable au plus générique."""
    candidates: list[list[str]] = []
    seen: set[tuple[str, ...]] = set()

    def add(command: list[str]) -> None:
        key = tuple(part.lower() for part in command)
        if key not in seen:
            seen.add(key)
            candidates.append(command)

    versions = ("313", "312", "314", "311", "310")

    venv = root / ".venv" / "Scripts" / "python.exe"
    if venv.exists():
        add([str(venv)])

    home = Path(os.environ.get("USERPROFILE", "") or ".")
    for name in ("anaconda3", "miniconda3"):
        exe = home / name / "python.exe"
        if exe.exists():
            add([str(exe)])

    local = Path(os.environ.get("LOCALAPPDATA", "") or ".")
    for version in versions:
        exe = local / "Programs" / "Python" / f"Python{version}" / "python.exe"
        if exe.exists():
            add([str(exe)])

    for version in versions:
        exe = Path(f"C:/Python{version}/python.exe")
        if exe.exists():
            add([str(exe)])

    launcher = shutil.which("py")
    if launcher:
        for version in versions:
            add([launcher, f"-3.{version[1:]}"])

    system = shutil.which("python")
    if system:
        add([system])

    return candidates


PROBE = (
    "import importlib.util as u\n"
    "names = {names!r}\n"
    "print(','.join(n for n in names if u.find_spec(n)))"
)


def installed_modules(command: list[str], names: tuple[str, ...]) -> set[str] | None:
    """Modules présents parmi `names`, ou None si l'interpréteur ne répond pas."""
    try:
        probe = subprocess.run(
            command + ["-c", PROBE.format(names=list(names))],
            capture_output=True,
            text=True,
            timeout=60,
            creationflags=NO_WINDOW,
        )
    except Exception:
        return None
    if probe.returncode != 0:
        return None
    return {name for name in probe.stdout.strip().split(",") if name}


def resolve_interpreters(
    root: Path, want_youtube: bool
) -> tuple[list[str] | None, list[str] | None, list[str]]:
    """Un Python pour Cadence, un pour YouTube Automate, en une passe de sondes."""
    wanted = CADENCE_MODULES + (YT_MODULES if want_youtube else ())
    cadence: list[str] | None = None
    youtube: list[str] | None = None
    fallback: list[str] = []
    for command in python_candidates(root):
        modules = installed_modules(command, wanted)
        if modules is None:
            continue
        if not fallback:
            fallback = command
        if cadence is None and set(CADENCE_MODULES) <= modules:
            cadence = command
        if want_youtube and youtube is None and set(YT_MODULES) <= modules:
            youtube = command
        if cadence and (youtube or not want_youtube):
            break
    return cadence, youtube, fallback


def ensure_requirements(command: list[str], root: Path, modules: tuple[str, ...]) -> bool:
    """Installe requirements.txt pour cet interpréteur, puis revérifie."""
    requirements = root / "requirements.txt"
    if not requirements.exists():
        return False
    print("  Installation des dépendances manquantes...")
    subprocess.run(command + ["-m", "pip", "install", "-r", str(requirements)], cwd=str(root))
    found = installed_modules(command, modules) or set()
    return set(modules) <= found


def free_port(preferred: int, attempts: int = 20) -> int:
    for port in range(preferred, preferred + attempts):
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
                return port
            except OSError:
                continue
    return preferred


def wait_online(url: str, process: subprocess.Popen, timeout: float = 90.0) -> bool:
    """Attend que le service réponde ; abandonne s'il s'est arrêté entre-temps."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2):
                return True
        except urllib.error.HTTPError:
            return True  # le serveur répond, le code de statut importe peu
        except Exception:
            time.sleep(0.4)
    return False


def stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=5)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass


def fail(message: str, details: str = "") -> None:
    print()
    print("  " + message)
    if details:
        print()
        for line in details.splitlines():
            print("  " + line)
    print()
    input("  Appuyez sur Entrée pour fermer cette fenêtre...")
    sys.exit(1)


def start_youtube(folder: Path, python: list[str], port: int) -> subprocess.Popen | None:
    environment = dict(os.environ)
    environment["YTA_HOST"] = HOST
    environment["YTA_PORT"] = str(port)
    environment["YTA_NO_BROWSER"] = "1"
    try:
        return subprocess.Popen(python + ["app.py"], cwd=str(folder), env=environment)
    except Exception as error:
        print(f"  [!] YouTube Automate n'a pas pu demarrer : {error}")
        return None


def main() -> None:
    try:
        os.system(f"title {TITLE}")
    except Exception:
        pass

    root = app_dir()
    script = root / "app.py"
    print()
    print(f"  {APP_NAME} - dossier : {root}")

    if not script.exists():
        fail(
            "app.py est introuvable.",
            "Placez Cadence.exe dans le dossier de l'application,\n"
            "à côté de app.py et du dossier web/.",
        )

    if not shutil.which("ffmpeg"):
        fail(
            "FFmpeg est introuvable.",
            "Installez-le puis relancez :\n"
            "    winget install Gyan.FFmpeg\n"
            "Fermez et rouvrez la fenêtre après l'installation.",
        )

    yt_root = None if os.environ.get("CADENCE_NO_YT") else youtube_dir(root)
    print("  Recherche des interpréteurs Python...")
    cadence_python, yt_python, fallback = resolve_interpreters(root, yt_root is not None)

    if cadence_python is None:
        if not fallback:
            fail(
                "Aucun Python n'a été trouvé.",
                "Installez Python 3.11 ou 3.12 depuis python.org,\n"
                "puis : python -m pip install -r requirements.txt",
            )
        if not ensure_requirements(fallback, root, CADENCE_MODULES):
            fail(
                "Les dépendances de Cadence n'ont pas pu être installées.",
                "Ouvrez un terminal dans le dossier et lancez :\n"
                "    python -m pip install -r requirements.txt",
            )
        cadence_python = fallback

    yt_note = ""
    if yt_root is None:
        yt_note = "dossier Youtube_Automate introuvable"
    elif yt_python is None:
        yt_note = "dependances manquantes : pip install -r requirements.txt"
        print()
        print("  [!] YouTube Automate est présent mais aucun Python n'a ses dépendances.")
        print(f"      Dans {yt_root} : python -m pip install -r requirements.txt")

    cadence_port = free_port(CADENCE_PORT)
    cadence_url = f"http://{HOST}:{cadence_port}"
    yt_port = free_port(YT_PORT)
    yt_url = f"http://{HOST}:{yt_port}" if (yt_root and yt_python) else ""

    print()
    print("  Démarrage des services...")
    try:
        cadence = subprocess.Popen(
            cadence_python + [str(script), "--host", HOST, "--port", str(cadence_port)],
            cwd=str(root),
        )
    except Exception as error:  # pragma: no cover - cas extrême
        fail("Le serveur de Cadence n'a pas pu démarrer.", str(error))

    youtube = None
    if yt_root and yt_python:
        youtube = start_youtube(yt_root, yt_python, yt_port)
        if youtube is None:
            yt_url = ""
            yt_note = "demarrage impossible"

    try:
        if not wait_online(f"{cadence_url}/api/health", cadence):
            stop(youtube)
            fail(
                "Cadence n'a pas répondu.",
                "Regardez les messages ci-dessus pour la cause exacte.",
            )
        print(f"  Cadence           : {cadence_url}")

        if youtube is not None:
            if wait_online(yt_url, youtube):
                print(f"  YouTube Automate  : {yt_url}")
            else:
                print("  [!] YouTube Automate n'a pas répondu, il sera marqué indisponible.")
                stop(youtube)
                youtube = None
                yt_url = ""
                yt_note = "le service ne repond pas"

        query = {"yt": yt_url} if yt_url else {"ytNote": yt_note}
        hub = f"{cadence_url}/hub.html?{urllib.parse.urlencode(query)}"
        print(f"  Choix des outils  : {hub}")
        print()
        print("  Fermez cette fenêtre pour arrêter les deux services.")
        print()
        if not os.environ.get("CADENCE_NO_BROWSER"):
            try:
                webbrowser.open(hub)
            except Exception:
                pass

        while True:
            if cadence.poll() is not None:
                break
            if youtube is not None and youtube.poll() is not None:
                print("  [!] YouTube Automate s'est arrêté. Cadence continue de tourner.")
                youtube = None
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        stop(youtube)
        stop(cadence)

    if cadence.returncode not in (0, None):
        print()
        print("  Cadence s'est arrêté avec une erreur.")
        input("  Appuyez sur Entrée pour fermer cette fenêtre...")


if __name__ == "__main__":
    main()
