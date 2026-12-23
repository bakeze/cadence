"""Fabrique les quatre installeurs : un fichier unique par édition.

    python build-installer.py

Résultat, dans `.build/` :

    Cadence-Editeur.exe    l'éditeur de sous-titres seul
    Cadence-Clips.exe      l'atelier de clips viraux
    YoutubeAutomate.exe    la file d'attente et la publication programmée
    Cadence-Suite.exe      les trois d'un coup

Chacun contient le code et sait installer tout le reste (Python, FFmpeg,
bibliothèques, modèle de transcription) sur une machine où rien n'est préparé.
Le destinataire télécharge celui qu'il veut et double-clique.

À ne pas confondre avec `build-exe.py`, qui produit `Cadence.exe` : ce dernier
est le lanceur de développement, il suppose un Python et un FFmpeg déjà
installés sur la machine. Celui-ci ne suppose rien.

L'exe est en « onefile » — une contrainte du besoin : on doit pouvoir envoyer un
fichier et un seul. Il se décompresse donc dans %TEMP% à chaque lancement, ce
que SmartScreen signale parfois au premier démarrage (voir docs/INSTALLEUR.md).
"""

from __future__ import annotations

import runpy
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / ".build"
PAYLOAD = BUILD / "payload.zip"

# Le code qui part dans l'exe. `data/` en est absent : ce sont les projets de
# cette machine-ci, parfois plusieurs gigaoctets, et chaque destinataire aura
# les siens. `models/` non plus : l'installeur le télécharge à l'arrivée.
FILES = (
    "app.py",
    "config.py",
    "encoder.py",
    "pipeline.py",
    "publish.py",
    "reframe.py",
    "viral.py",
    "requirements.txt",
    "requirements-clips.txt",
    # `VERSION` doit voyager avec le code : c'est lui que l'installeur compare
    # à la dernière version publiée pour décider s'il y a une mise à jour.
    "VERSION",
    "README.md",
    "LICENSE",
)
# `demo/` part aussi : une vidéo de 23 secondes et ses sous-titres, de quoi
# essayer l'éditeur tout de suite sans aller chercher une vidéo à soi.
FOLDERS = ("web", "docs", "demo", "youtube")

# Les quatre exe publiés. Le code embarqué est le même dans tous : seule
# l'étiquette `EDITION`, lue au démarrage, décide de ce qui s'installe et de ce
# qui se lance. Deux mégaoctets de code en trop ne se voient pas, et une seule
# `payload.zip` sert alors aux mises à jour de toutes les éditions.
EDITIONS = {
    "editeur": "Cadence-Editeur",
    "clips": "Cadence-Clips",
    "youtube": "YoutubeAutomate",
    "suite": "Cadence-Suite",
}

# Jamais dans l'archive, où qu'ils se trouvent dans l'arborescence.
EXCLUDED_DIRS = {"__pycache__", ".git", ".venv", "node_modules", ".tmp", "videos"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".log"}

# Fichiers propres à la machine qui compile. L'archive parcourt le disque, pas
# Git : sans cette liste, un `token.json` laissé par un essai local partirait
# chez tous les utilisateurs, qui publieraient alors sur la chaîne du
# développeur. `client_app.json` n'y est pas : c'est l'identifiant de
# l'application, et lui doit voyager.
EXCLUDED_NAMES = {
    "token.json", "client_secret.json", ".session_secret",
    "settings.json", "queue_draft.json", "uploads_history.json",
}


def make_payload() -> Path:
    """Range le code dans une archive unique, embarquée telle quelle dans l'exe."""
    BUILD.mkdir(exist_ok=True)
    PAYLOAD.unlink(missing_ok=True)

    missing = [name for name in FILES if not (ROOT / name).exists()]
    if missing:
        raise SystemExit(f"Fichiers introuvables : {', '.join(missing)}")

    count = 0
    with zipfile.ZipFile(PAYLOAD, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name in FILES:
            bundle.write(ROOT / name, name)
            count += 1
        for folder in FOLDERS:
            source = ROOT / folder
            if not source.is_dir():
                print(f"  (dossier {folder}/ absent, ignoré)")
                continue
            for path in sorted(source.rglob("*")):
                if not path.is_file():
                    continue
                if path.suffix.lower() in EXCLUDED_SUFFIXES:
                    continue
                if EXCLUDED_DIRS & set(path.relative_to(ROOT).parts):
                    continue
                if path.name in EXCLUDED_NAMES:
                    print(f"  (fichier local {path.name} exclu)")
                    continue
                bundle.write(path, str(path.relative_to(ROOT)).replace("\\", "/"))
                count += 1

    size = PAYLOAD.stat().st_size / 1024 / 1024
    print(f"  Archive du code : {count} fichiers, {size:.1f} Mo")
    return PAYLOAD


def make_icon() -> Path | None:
    """Réutilise l'icône de `build-exe.py` : une seule marque, un seul code."""
    script = ROOT / "build-exe.py"
    if not script.exists():
        return None
    try:
        return runpy.run_path(str(script))["make_icon"]()
    except Exception as error:  # Pillow absent et aucune icône déjà fabriquée
        print(f"  (icône par défaut : {error})")
        return None


def build_one(edition: str, name: str, payload: Path, icon: Path | None) -> Path:
    """Compile l'exe d'une édition : même source, étiquette différente."""
    separator = ";" if sys.platform == "win32" else ":"
    # La destination d'un `--add-data` est un *dossier*, pas un nom de fichier :
    # le marqueur doit donc déjà s'appeler EDITION, dans un dossier par édition.
    marker = BUILD / f"edition-{edition}" / "EDITION"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(edition, encoding="utf-8")

    dist = BUILD / f"dist-{edition}"
    shutil.rmtree(dist, ignore_errors=True)
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--console",
        "--name",
        name,
        # L'archive du code voyage à l'intérieur de l'exe ; l'installeur la
        # retrouve dans sys._MEIPASS, avec l'étiquette de son édition.
        "--add-data",
        f"{payload}{separator}.",
        "--add-data",
        f"{marker}{separator}.",
        # L'installeur n'utilise que la bibliothèque standard : tout exclure
        # garde les exe petits, donc envoyables.
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "PIL",
        "--distpath",
        str(dist),
        "--workpath",
        str(BUILD / f"work-{edition}"),
        "--specpath",
        str(BUILD),
        "--noconfirm",
        "--clean",
        str(ROOT / "installer" / "cadence_setup.py"),
    ]
    if icon:
        command[7:7] = ["--icon", str(icon)]

    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout[-3000:])
        print(result.stderr[-3000:])
        sys.exit(result.returncode)

    final = BUILD / f"{name}.exe"
    final.unlink(missing_ok=True)
    shutil.move(str(dist / f"{name}.exe"), str(final))

    shutil.rmtree(BUILD / f"work-{edition}", ignore_errors=True)
    shutil.rmtree(dist, ignore_errors=True)
    shutil.rmtree(marker.parent, ignore_errors=True)
    return final


def main() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller manquant. Installation...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    payload = make_payload()
    icon = make_icon()

    print(f"  Compilation de {len(EDITIONS)} editions...")
    built: list[Path] = []
    for edition, name in EDITIONS.items():
        exe = build_one(edition, name, payload, icon)
        built.append(exe)
        print(f"    {name + '.exe':28s} {exe.stat().st_size / 1024 / 1024:5.1f} Mo")

    payload.unlink(missing_ok=True)

    print()
    print(f"  OK : {len(built)} fichiers dans {BUILD}")
    print("  Chacun s'installe seul ; le destinataire choisit celui qu'il veut.")


if __name__ == "__main__":
    main()
