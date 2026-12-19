"""Fabrique Cadence.exe (lanceur à double-cliquer) à partir de launcher.py.

    python build-exe.py

L'exe ne contient pas l'application : il démarre `app.py` avec le Python de la
machine. Il reste donc minuscule et suit automatiquement les évolutions du code.

Le build est volontairement en mode « dossier » : un exe « onefile » se
décompresse dans %TEMP% à chaque lancement, ce que l'antivirus de Windows peut
bloquer. Ici, rien n'est extrait — les fichiers nécessaires vivent dans le
dossier `.cadence` à côté de l'exe.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / ".build"
ICON = BUILD / "cadence.ico"
CONTENTS = ".cadence"


def make_icon() -> Path:
    """Carré arrondi violet avec les quatre carrés de la marque.

    Sans Pillow, on réutilise l'icône déjà fabriquée : le build reste possible
    dans un environnement minimal.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        if ICON.exists():
            print("Pillow absent : réutilisation de l'icône existante.")
            return ICON
        raise

    sizes = [16, 24, 32, 48, 64, 128, 256]
    base = 256
    image = Image.new("RGBA", (base, base), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    top = (96, 93, 255)
    bottom = (139, 92, 246)
    for y in range(base):
        ratio = y / (base - 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        draw.line([(0, y), (base, y)], fill=color + (255,))

    mask = Image.new("L", (base, base), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, base - 1, base - 1], radius=58, fill=255)
    image.putalpha(mask)

    cell = 64
    gap = 18
    start = (base - (cell * 2 + gap)) // 2
    opacities = (235, 150, 195, 255)
    for index, (row, column) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        x = start + column * (cell + gap)
        y = start + row * (cell + gap)
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).rounded_rectangle(
            [x, y, x + cell, y + cell], radius=14, fill=(255, 255, 255, opacities[index])
        )
        image = Image.alpha_composite(image, overlay)

    BUILD.mkdir(exist_ok=True)
    image.save(ICON, sizes=[(s, s) for s in sizes])
    return ICON


def main() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller manquant. Installation...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    icon = make_icon()
    print(f"Icone : {icon}")

    dist = BUILD / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onedir",
        "--console",
        "--name",
        "Cadence",
        "--icon",
        str(icon),
        "--contents-directory",
        CONTENTS,
        "--distpath",
        str(dist),
        "--workpath",
        str(BUILD / "work"),
        "--specpath",
        str(BUILD),
        "--noconfirm",
        "--clean",
        str(ROOT / "launcher.py"),
    ]
    print("Compilation...")
    result = subprocess.run(command, cwd=str(ROOT))
    if result.returncode != 0:
        sys.exit(result.returncode)

    produced = dist / "Cadence"
    target_contents = ROOT / CONTENTS
    shutil.rmtree(target_contents, ignore_errors=True)
    shutil.copytree(produced / CONTENTS, target_contents)
    shutil.copy2(produced / "Cadence.exe", ROOT / "Cadence.exe")

    shutil.rmtree(BUILD / "work", ignore_errors=True)
    shutil.rmtree(dist, ignore_errors=True)

    exe = ROOT / "Cadence.exe"
    total = sum(f.stat().st_size for f in target_contents.rglob("*") if f.is_file())
    print(f"\nOK : {exe}")
    print(f"     {exe.stat().st_size / 1024 / 1024:.1f} Mo + dossier {CONTENTS} ({total / 1024 / 1024:.1f} Mo)")
    print("Double-cliquez sur Cadence.exe pour lancer l'application.")


if __name__ == "__main__":
    main()
