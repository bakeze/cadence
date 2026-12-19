"""Fabrique Cadence-Installeur.exe : le fichier unique à envoyer.

    python build-installer.py

Résultat : `.build/Cadence-Installeur.exe`, un seul fichier qui contient le code
de Cadence et sait installer tout le reste (Python, FFmpeg, bibliothèques,
modèle de transcription) sur une machine où rien n'est préparé.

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
OUTPUT_NAME = "Cadence-Installeur"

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
    # `VERSION` doit voyager avec le code : c'est lui que l'installeur compare
    # à la dernière version publiée pour décider s'il y a une mise à jour.
    "VERSION",
    "README.md",
    "LICENSE",
)
# `demo/` part aussi : une vidéo de 23 secondes et ses sous-titres, de quoi
# essayer l'éditeur tout de suite sans aller chercher une vidéo à soi.
FOLDERS = ("web", "docs", "demo")

# Jamais dans l'archive, où qu'ils se trouvent dans l'arborescence.
EXCLUDED_DIRS = {"__pycache__", ".git", ".venv", "node_modules", ".tmp"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".log"}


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


def main() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller manquant. Installation...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    payload = make_payload()
    icon = make_icon()

    dist = BUILD / "dist-installer"
    shutil.rmtree(dist, ignore_errors=True)
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--console",
        "--name",
        OUTPUT_NAME,
        # L'archive du code voyage à l'intérieur de l'exe ; l'installeur la
        # retrouve dans sys._MEIPASS.
        "--add-data",
        f"{payload}{';' if sys.platform == 'win32' else ':'}.",
        # L'installeur n'utilise que la bibliothèque standard : tout exclure
        # garde l'exe petit, donc envoyable.
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "PIL",
        "--distpath",
        str(dist),
        "--workpath",
        str(BUILD / "work-installer"),
        "--specpath",
        str(BUILD),
        "--noconfirm",
        "--clean",
        str(ROOT / "installer" / "cadence_setup.py"),
    ]
    if icon:
        command[7:7] = ["--icon", str(icon)]

    print("  Compilation...")
    result = subprocess.run(command, cwd=str(ROOT))
    if result.returncode != 0:
        sys.exit(result.returncode)

    produced = dist / f"{OUTPUT_NAME}.exe"
    final = BUILD / f"{OUTPUT_NAME}.exe"
    final.unlink(missing_ok=True)
    shutil.move(str(produced), str(final))

    shutil.rmtree(BUILD / "work-installer", ignore_errors=True)
    shutil.rmtree(dist, ignore_errors=True)
    payload.unlink(missing_ok=True)

    print()
    print(f"  OK : {final}")
    print(f"       {final.stat().st_size / 1024 / 1024:.1f} Mo - un seul fichier a envoyer")
    print()
    print("  Le destinataire double-clique dessus : Cadence s'installe puis s'ouvre.")


if __name__ == "__main__":
    main()
