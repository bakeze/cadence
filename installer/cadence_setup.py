"""Installeur autonome : un seul fichier à envoyer, une édition par fichier.

Compilé par `build-installer.py` en quatre exe — éditeur, clips, YouTube
Automate, suite complète — ce programme est tout ce qu'une personne doit
recevoir. Au premier lancement il annonce ce qu'il va faire, attend un oui,
installe son édition dans le profil de l'utilisateur puis la démarre ; ensuite
il ne fait que la démarrer. Rien à installer à la main, pas de droits
administrateur, pas de Python préalable.

Les quatre éditions partagent une seule installation : installer l'atelier
après l'éditeur ajoute OpenCV et yt-dlp, sans retélécharger l'interpréteur ni
FFmpeg. Chacune a son raccourci et son exe, et toutes se désinstallent
ensemble.

Ce qu'il met en place dans %LOCALAPPDATA%\\Cadence :

    app\\                le code de Cadence (embarqué dans l'exe)
    app\\youtube\\        le code de YouTube Automate
    runtime\\python\\     un CPython complet et autonome (python-build-standalone)
    runtime\\ffmpeg\\     ffmpeg.exe et ffprobe.exe
    app\\models\\         le modèle de transcription « Rapide », pré-téléchargé
    stamps\\             les marqueurs d'étapes déjà faites

Pourquoi un interpréteur téléchargé plutôt qu'un exe qui contient tout :
faster-whisper, OpenCV et FFmpeg pèsent près d'un gigaoctet une fois réunis,
ce qui ne s'envoie ni par mail ni par WhatsApp. Ici l'exe reste de l'ordre de
la dizaine de mégaoctets et va chercher le reste à la première ouverture.

Pourquoi python-build-standalone et non le paquet « embeddable » de python.org :
ce dernier n'embarque pas msvcp140.dll, dont ctranslate2 (le moteur de
faster-whisper) a besoin. L'installation réussirait, la transcription non.

À chaque démarrage, il regarde si une version plus récente a été publiée sur
GitHub et la propose. Seules les versions *publiées* comptent : `release.py`
crée la release, et c'est elle qui déclenche la proposition — pousser du code
sur la branche ne dérange personne.

Options (rarement utiles) :
    --reparer         refait l'installation sans retélécharger ce qui est bon
    --desinstaller    supprime l'installation
    --maj             repropose une mise à jour précédemment refusée
    --sans-maj        ne vérifie pas les mises à jour ce coup-ci
    --sans-modele     n'installe pas le modèle de transcription
    --sans-navigateur n'ouvre pas le navigateur au démarrage
    --oui             accepte l'installation sans poser la question
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
from typing import Callable

APP_NAME = "Cadence"
HOST = "127.0.0.1"
PORT = int(os.environ.get("CADENCE_PORT", "7860"))
YT_PORT = int(os.environ.get("CADENCE_YT_PORT", "8787"))

# Les quatre éditions proposées au téléchargement. Le code est le même dans
# toutes — il pèse deux mégaoctets, le séparer ne ferait rien gagner. Ce qui
# change vraiment, c'est ce qu'on installe à côté : OpenCV et yt-dlp ne servent
# qu'aux clips, FFmpeg et le modèle ne servent pas à YouTube Automate, et les
# bibliothèques Google ne servent qu'à lui.
#
#   cadence     démarre l'éditeur / l'atelier Cadence
#   youtube     démarre YouTube Automate
#   requirements  fichiers à installer, dans l'ordre
#   ffmpeg      FFmpeg est-il nécessaire
#   modele      le modèle de transcription est-il nécessaire
#   page        ce qu'ouvre le navigateur
#   poids       volume téléchargé annoncé avant d'installer
#   duree       temps annoncé avant d'installer
#
# `poids` et `duree` ne servent qu'à l'écran de bienvenue : qui accepte une
# installation a le droit de savoir ce qu'elle coûte. Ordres de grandeur du
# détail dressé dans docs/INSTALLEUR.md, arrondis vers le haut — le débit et
# l'antivirus changent tout, autant ne pas promettre trop beau.
EDITIONS: dict[str, dict] = {
    "editeur": {
        "nom": "Cadence Éditeur",
        "resume": "éditeur de sous-titres",
        "cadence": True,
        "youtube": False,
        "requirements": ("requirements.txt",),
        "ffmpeg": True,
        "modele": True,
        "page": "/",
        "poids": "600 Mo",
        "duree": "5 a 15 min",
    },
    "clips": {
        "nom": "Cadence Clips",
        "resume": "atelier de clips viraux",
        "cadence": True,
        "youtube": False,
        "requirements": ("requirements-clips.txt",),
        "ffmpeg": True,
        "modele": True,
        "page": "/clips.html",
        "poids": "700 Mo",
        "duree": "5 a 15 min",
    },
    "youtube": {
        "nom": "YouTube Automate",
        "resume": "file d'attente et publication programmée",
        "cadence": False,
        "youtube": True,
        "requirements": ("youtube/requirements.txt",),
        "ffmpeg": False,
        "modele": False,
        "page": "",
        "poids": "150 Mo",
        "duree": "1 a 3 min",
    },
    "suite": {
        "nom": "Cadence Suite",
        "resume": "les trois outils",
        "cadence": True,
        "youtube": True,
        "requirements": ("requirements-clips.txt", "youtube/requirements.txt"),
        "ffmpeg": True,
        "modele": True,
        "page": "/hub.html",
        "poids": "800 Mo",
        "duree": "5 a 15 min",
    },
}
DEFAULT_EDITION = "suite"

# Interpréteur autonome : archive figée, pour que deux personnes installent
# exactement la même chose, aujourd'hui comme dans six mois.
PYTHON_RELEASE = "20261215"
PYTHON_VERSION = "3.12.16"
PYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/"
    f"{PYTHON_RELEASE}/cpython-{PYTHON_VERSION}%2B{PYTHON_RELEASE}"
    "-x86_64-pc-windows-msvc-install_only.tar.gz"
)
# Volontairement en x86_64 même sur un Windows ARM : les roues de ctranslate2
# et d'OpenCV n'existent pas en win-arm64, et l'émulation les fait tourner.

# FFmpeg : la page de Gyan sert toujours la dernière version « essentials » à
# cette adresse. BtbN prend le relais si elle ne répond pas.
FFMPEG_URLS = (
    "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
    "ffmpeg-master-latest-win64-gpl.zip",
)

# Dépôt public d'où viennent les mises à jour. Seules les versions *publiées*
# (une release GitHub, créée par `release.py`) sont proposées : pousser du code
# ne dérange personne tant que la release n'est pas faite.
REPO = "bakeze/cadence"
RELEASE_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASE_PAGE = f"https://github.com/{REPO}/releases/latest"
# Nom de la pièce jointe qui contient le code : la même archive que celle
# embarquée dans l'exe, donc une mise à jour pèse quelques mégaoctets et non
# les 550 Mo de l'installation complète.
PAYLOAD_ASSET = "payload.zip"
UPDATE_TIMEOUT = 8.0

# Modèle de transcription pré-installé : celui que l'interface appelle
# « Rapide ». Sans lui, la première transcription devrait le télécharger, ce
# qui ressemble à un plantage quand on ne s'y attend pas.
MODEL_REPO = "Systran/faster-whisper-base"
MODEL_DIR_NAME = "faster-whisper-base"

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

INSTALL_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_NAME
APP_DIR = INSTALL_DIR / "app"
RUNTIME_DIR = INSTALL_DIR / "runtime"
PYTHON_DIR = RUNTIME_DIR / "python"
PYTHON_EXE = PYTHON_DIR / "python.exe"
FFMPEG_DIR = RUNTIME_DIR / "ffmpeg"
STAMP_DIR = INSTALL_DIR / "stamps"
DOWNLOAD_DIR = INSTALL_DIR / "_telechargements"
YT_DIR = APP_DIR / "youtube"


def read_edition() -> str:
    """Édition gravée dans l'exe à la compilation, « suite » à défaut.

    Les quatre exe publiés partagent ce fichier source : seule cette étiquette
    les distingue. Hors de l'exe — en développement — on prend la suite, qui
    installe tout.
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    try:
        value = (base / "EDITION").read_text(encoding="utf-8").strip()
    except OSError:
        value = ""
    return value if value in EDITIONS else DEFAULT_EDITION


EDITION = read_edition()
PLAN = EDITIONS[EDITION]
TITLE = str(PLAN["nom"])
# Un exe et un raccourci par édition : installer l'atelier ne doit pas
# remplacer l'éditeur déjà présent, les deux cohabitent dans la même
# installation et partagent l'interpréteur et FFmpeg.
INSTALLED_EXE = INSTALL_DIR / f"{EDITION}.exe"


# ---------------------------------------------------------------------------
# Affichage
# ---------------------------------------------------------------------------

def setup_console() -> None:
    """Une console qui accepte les accents, quel que soit le Windows.

    `line_buffering` compte autant que l'encodage : sortie redirigée vers un
    fichier, Python passe en tampon de bloc et les étapes n'apparaissent qu'à
    la fin — or c'est justement ce journal qu'on demande en cas de pépin.
    """
    try:
        os.system(f"title {TITLE}")
        os.system("chcp 65001 >nul")
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        except Exception:
            pass


def banner() -> None:
    title = f"{PLAN['nom']} - {PLAN['resume']}"
    rule = "=" * len(title)
    print()
    print(f"  {rule}")
    print(f"  {title}")
    print(f"  {rule}")
    print()


def step(number: int, total: int, label: str) -> None:
    print(f"  [{number}/{total}] {label}")


def done(message: str) -> None:
    print(f"        {message}")


def pause(prompt: str = "  Appuyez sur Entrée pour fermer cette fenêtre...") -> None:
    try:
        input(prompt)
    except EOFError:
        pass


def fail(message: str, details: str = "") -> None:
    print()
    print(f"  [ERREUR] {message}")
    if details:
        print()
        for line in details.splitlines():
            print(f"  {line}")
    print()
    pause()
    sys.exit(1)


# ---------------------------------------------------------------------------
# Première ouverture : dire ce qui va se passer, et le faire valider
# ---------------------------------------------------------------------------

def install_plan(options: set[str]) -> list[str]:
    """Les étapes de la première installation, dans l'ordre où elles arrivent.

    Construite à partir de `PLAN` et des options, exactement comme la liste de
    tâches de `main` : les deux doivent dire la même chose, sinon l'écran de
    bienvenue promet une chose et l'installation en fait une autre.
    """
    lines = [
        f"Creer le dossier {INSTALL_DIR}",
        "Telecharger un Python autonome (90 Mo), pour cette application seule",
    ]
    if PLAN["ffmpeg"]:
        lines.append("Telecharger FFmpeg (environ 80 Mo), qui decoupe et encode les videos")
    lines.append("Installer les bibliotheques Python dont l'application a besoin")
    if PLAN["modele"] and "--sans-modele" not in options:
        lines.append("Telecharger le modele de transcription Rapide (environ 150 Mo)")
    lines.append(f"Poser le raccourci {TITLE} (Bureau et menu Demarrer)")
    if "--sans-navigateur" not in options:
        lines.append(f"Ouvrir {PLAN['nom']} dans votre navigateur")
    return lines


def confirm_install(options: set[str]) -> bool:
    """Annonce l'installation et attend un oui. Rend False si c'est non.

    Sans cette question, un double-clic lançait séance tenante un gigaoctet et
    demi de téléchargements dans une fenêtre noire muette : on ne savait ni ce
    qui s'installait, ni où, ni combien de temps ça allait durer, ni comment
    revenir en arrière. Tout est dit ici, avant que rien ne soit écrit.

    Seule la première ouverture la pose : ensuite il n'y a plus rien à
    installer, seulement l'application à démarrer. Une mise à jour, elle, a
    déjà sa propre question.
    """
    print(f"  Premiere ouverture de {PLAN['nom']} sur cet ordinateur.")
    print("  Rien n'est installe tant que vous n'avez pas repondu oui.")
    print()
    print("  Ce qui va etre fait, une seule fois :")
    print()
    for number, line in enumerate(install_plan(options), start=1):
        print(f"    {number}. {line}")
    print()
    print("  A savoir :")
    print(f"    - Environ {PLAN['poids']} a telecharger, et {PLAN['duree']} la premiere")
    print("      fois selon votre connexion. Ensuite, le demarrage est immediat.")
    print("    - Aucun droit administrateur : tout tient dans votre profil utilisateur.")
    print("    - Rien n'est ajoute a Windows, aucun service ne tourne en arriere-plan.")
    print("    - Une connexion Internet est necessaire pour cette premiere fois.")
    print("    - Cette fenetre EST l'application : la fermer arrete tout.")
    print("    - Pour tout retirer : ce meme fichier, avec l'option --desinstaller.")
    print()

    # `--oui` existe pour les installations scriptées : sans lui, une entrée
    # redirigée répond non et l'installation ne partirait jamais.
    if "--oui" in options:
        print("  Accord donne en ligne de commande (--oui).")
        print()
        return True

    if ask_yes("Installer maintenant ?", indent="  "):
        print()
        return True

    print()
    print("  Rien n'a ete installe. Relancez ce fichier quand vous voudrez.")
    print()
    pause()
    return False


# ---------------------------------------------------------------------------
# Téléchargements
# ---------------------------------------------------------------------------

def download(url: str, target: Path, label: str) -> None:
    """Télécharge en montrant la progression, puis publie le fichier d'un bloc.

    L'écriture passe par un `.part` renommé à la fin : une coupure de réseau ne
    laisse jamais une archive à moitié écrite qui serait reprise telle quelle
    au lancement suivant.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "Cadence-Installeur"})
    with urllib.request.urlopen(request, timeout=60) as response:
        total = int(response.headers.get("Content-Length") or 0)
        read = 0
        with part.open("wb") as handle:
            while True:
                chunk = response.read(262144)
                if not chunk:
                    break
                handle.write(chunk)
                read += len(chunk)
                if total:
                    percent = read * 100 // total
                    progress = (
                        f"{percent:3d}%  {read / 1048576:.0f}/{total / 1048576:.0f} Mo"
                    )
                else:
                    progress = f"{read / 1048576:.0f} Mo"
                print(f"\r        {label} {progress}   ", end="", flush=True)
    print(f"\r        {label} : termine" + " " * 28)
    part.replace(target)


def download_first(urls: tuple[str, ...], target: Path, label: str) -> None:
    """Essaie plusieurs miroirs : un lien mort ne doit pas bloquer l'installation."""
    errors: list[str] = []
    for url in urls:
        try:
            download(url, target, label)
            return
        except Exception as error:  # réseau, 404, miroir indisponible
            errors.append(f"{url} -> {error}")
            print(f"\r        {label} : miroir indisponible, essai suivant..." + " " * 12)
    raise RuntimeError("\n".join(errors))


# ---------------------------------------------------------------------------
# Marqueurs d'étapes
# ---------------------------------------------------------------------------

def stamp_path(name: str) -> Path:
    return STAMP_DIR / f"{name}.txt"


def stamp_matches(name: str, value: str) -> bool:
    try:
        return stamp_path(name).read_text(encoding="utf-8").strip() == value
    except OSError:
        return False


def write_stamp(name: str, value: str) -> None:
    STAMP_DIR.mkdir(parents=True, exist_ok=True)
    stamp_path(name).write_text(value, encoding="utf-8")


# ---------------------------------------------------------------------------
# Étapes d'installation
# ---------------------------------------------------------------------------

def payload_zip() -> Path:
    """L'archive du code, embarquée dans l'exe (ou à côté, en développement)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "payload.zip"


def version_tuple(value: str) -> tuple[int, ...]:
    """« v1.10.2 » -> (1, 10, 2), pour comparer deux versions par leurs nombres.

    Comparer les chaînes ne marche pas : « 1.9.0 » > « 1.10.0 » en ordre
    alphabétique. Les morceaux non numériques sont ignorés, ce qui suffit au
    versionnage simple employé ici.
    """
    parts: list[int] = []
    for chunk in str(value).strip().lstrip("vV").split("."):
        digits = "".join(character for character in chunk if character.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts) or (0,)


def installed_version() -> str:
    try:
        return (APP_DIR / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def extract_app(archive: Path) -> None:
    """Pose le code par-dessus l'existant, sans toucher au reste.

    L'extraction n'écrase que les fichiers livrés : `app/data/` — les projets
    et la clé d'API — et `app/models/` survivent donc aux mises à jour.
    """
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(APP_DIR)


def install_app() -> None:
    """Dépose le code embarqué dans l'exe, sauf si l'installation est plus récente.

    Un exe fabriqué il y a trois mois contient du code de trois mois. Sans
    cette comparaison, le relancer réinstallerait l'ancienne version par-dessus
    les mises à jour déjà appliquées — et le ferait à chaque démarrage.
    """
    archive = payload_zip()
    if not archive.exists():
        fail(
            "Le programme d'installation est incomplet.",
            "L'archive du code est absente de l'exécutable.\n"
            "Retéléchargez Cadence-Installeur.exe.",
        )

    try:
        with zipfile.ZipFile(archive) as bundle:
            embedded = bundle.read("VERSION").decode("utf-8").strip()
    except (KeyError, OSError, UnicodeDecodeError):
        embedded = "0.0.0"

    present = (APP_DIR / "app.py").exists()
    current = installed_version()
    if present and version_tuple(current) > version_tuple(embedded):
        done(f"version {current} deja installee, plus recente que l'exe ({embedded})")
        return

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if present and stamp_matches("app", digest):
        done(f"version {current} deja a jour")
        return

    extract_app(archive)
    write_stamp("app", digest)
    done(f"version {embedded} installee dans {APP_DIR}")


def install_python() -> None:
    if PYTHON_EXE.exists() and stamp_matches("python", f"{PYTHON_VERSION}+{PYTHON_RELEASE}"):
        done(f"Python {PYTHON_VERSION} deja present")
        return
    archive = DOWNLOAD_DIR / "python.tar.gz"
    try:
        download(PYTHON_URL, archive, "Python")
    except Exception as error:
        fail(
            "Le telechargement de Python a echoue.",
            f"{error}\n\nVerifiez votre connexion Internet puis relancez.",
        )
    shutil.rmtree(PYTHON_DIR, ignore_errors=True)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as bundle:
        # L'archive contient un unique dossier `python/` : il devient PYTHON_DIR.
        bundle.extractall(RUNTIME_DIR, filter="data")
    archive.unlink(missing_ok=True)
    if not PYTHON_EXE.exists():
        fail("L'interpreteur Python n'a pas pu etre installe.")
    write_stamp("python", f"{PYTHON_VERSION}+{PYTHON_RELEASE}")
    done(f"Python {PYTHON_VERSION} installe")


def install_ffmpeg() -> None:
    ffmpeg = FFMPEG_DIR / "ffmpeg.exe"
    ffprobe = FFMPEG_DIR / "ffprobe.exe"
    if ffmpeg.exists() and ffprobe.exists():
        done("deja present")
        return
    archive = DOWNLOAD_DIR / "ffmpeg.zip"
    try:
        download_first(FFMPEG_URLS, archive, "FFmpeg")
    except Exception as error:
        fail(
            "Le telechargement de FFmpeg a echoue.",
            f"{error}\n\nVerifiez votre connexion Internet puis relancez.",
        )
    FFMPEG_DIR.mkdir(parents=True, exist_ok=True)
    wanted = {"ffmpeg.exe", "ffprobe.exe"}
    with zipfile.ZipFile(archive) as bundle:
        for entry in bundle.namelist():
            name = entry.rsplit("/", 1)[-1]
            if name in wanted and "/bin/" in entry:
                with bundle.open(entry) as source, (FFMPEG_DIR / name).open("wb") as target:
                    shutil.copyfileobj(source, target)
    archive.unlink(missing_ok=True)
    if not (ffmpeg.exists() and ffprobe.exists()):
        fail("FFmpeg n'a pas pu etre installe.")
    done("ffmpeg et ffprobe installes")


# ---------------------------------------------------------------------------
# Mise à jour depuis GitHub
# ---------------------------------------------------------------------------

def latest_release() -> dict[str, str] | None:
    """Dernière version publiée, ou None si GitHub ne répond pas.

    Jamais bloquant : sans réseau, derrière un proxy d'entreprise ou si le quota
    anonyme de l'API est atteint, on rend None et Cadence démarre normalement.
    """
    request = urllib.request.Request(
        RELEASE_API,
        headers={"User-Agent": "Cadence-Installeur", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=UPDATE_TIMEOUT) as response:
            release = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    tag = str(release.get("tag_name") or "").strip()
    if not tag:
        return None
    asset = next(
        (
            item
            for item in (release.get("assets") or [])
            if item.get("name") == PAYLOAD_ASSET and item.get("browser_download_url")
        ),
        None,
    )
    if asset is None:
        return None
    return {
        "version": tag.lstrip("vV"),
        "notes": str(release.get("body") or "").strip(),
        "url": str(asset["browser_download_url"]),
    }


def ask_yes(question: str, indent: str = "        ") -> bool:
    """Question fermée, oui par défaut. Une entrée fermée répond non.

    Lancé depuis un raccourci, l'installeur a bien une console ; mais lancé par
    un script ou avec l'entrée redirigée, `input` lève EOFError — refuser est
    alors le seul choix sûr, on ne modifie pas une installation sans accord.

    L'indentation suit l'endroit où la question est posée : décalée sous une
    étape numérotée, alignée sur la marge pour l'écran de bienvenue.
    """
    try:
        answer = input(f"{indent}{question} [O/n] ").strip().lower()
    except EOFError:
        return False
    return answer in ("", "o", "oui", "y", "yes")


def check_update() -> bool:
    """Propose la dernière version publiée. Rend True si le code a été remplacé."""
    current = installed_version()
    release = latest_release()
    if release is None:
        done("verification impossible (hors ligne ?), on garde la version installee")
        return False

    if version_tuple(release["version"]) <= version_tuple(current):
        done(f"version {current} : c'est la plus recente")
        return False

    if stamp_matches("skipped", release["version"]):
        done(f"version {release['version']} disponible, refusee precedemment")
        print("        Pour l'installer finalement : relancez avec --maj")
        return False

    print(f"        Version installee : {current}")
    print(f"        Version publiee   : {release['version']}")
    if release["notes"]:
        print()
        print("        Nouveautes :")
        for line in release["notes"].splitlines()[:8]:
            print(f"          {line}")
    print()
    if not ask_yes("Installer cette mise a jour maintenant ?"):
        write_stamp("skipped", release["version"])
        done("mise a jour reportee ; elle ne sera plus proposee pour cette version")
        return False

    archive = DOWNLOAD_DIR / "update.zip"
    try:
        download(release["url"], archive, "Mise a jour")
    except Exception as error:
        done(f"[!] telechargement impossible : {error}")
        done("Cadence demarre avec la version installee.")
        return False

    try:
        extract_app(archive)
    except Exception as error:
        fail(
            "La mise a jour n'a pas pu etre appliquee.",
            f"{error}\n\nRelancez avec --reparer pour remettre l'installation d'aplomb.",
        )
    finally:
        archive.unlink(missing_ok=True)

    # Le code a changé sous les pieds du marqueur de l'exe : on l'invalide pour
    # que `install_app` reparte de la comparaison de versions au prochain
    # démarrage, et on oublie un éventuel refus devenu sans objet.
    stamp_path("app").unlink(missing_ok=True)
    stamp_path("skipped").unlink(missing_ok=True)
    done(f"version {release['version']} installee")
    return True


def requirements_files() -> list[Path]:
    return [APP_DIR / name for name in PLAN["requirements"]]


def requirements_digest() -> str:
    """Empreinte des fichiers de cette édition, interpréteur compris.

    Deux éditions ont deux listes, donc deux empreintes : installer l'atelier
    après l'éditeur ajoute bien OpenCV au lieu de se croire déjà à jour.
    """
    blob = b"".join(
        path.read_bytes() if path.exists() else b"" for path in requirements_files()
    )
    return hashlib.sha256(blob + PYTHON_VERSION.encode() + EDITION.encode()).hexdigest()


def install_requirements() -> None:
    """Installe les bibliothèques dans l'interpréteur de l'installation, et nulle part ailleurs."""
    digest = requirements_digest()
    if stamp_matches(f"deps-{EDITION}", digest):
        done("deja a jour")
        return
    missing = [path for path in requirements_files() if not path.exists()]
    if missing:
        fail(f"Fichier introuvable dans l'installation : {missing[0].name}")

    print("        Premiere installation : comptez quelques minutes.")
    print()
    command = [
        str(PYTHON_EXE),
        "-m",
        "pip",
        "install",
        "--no-warn-script-location",
        "--disable-pip-version-check",
    ]
    for path in requirements_files():
        command += ["-r", str(path)]

    result = subprocess.run(command, cwd=str(APP_DIR))
    if result.returncode != 0:
        # pip absent de l'archive : on le réamorce une fois avant d'abandonner.
        subprocess.run([str(PYTHON_EXE), "-m", "ensurepip", "--upgrade"], cwd=str(APP_DIR))
        result = subprocess.run(command, cwd=str(APP_DIR))
    if result.returncode != 0:
        fail(
            "Les bibliotheques n'ont pas pu etre installees.",
            "Les messages ci-dessus donnent la cause exacte.\n"
            "Une coupure de reseau est la raison la plus frequente : relancez.",
        )
    write_stamp(f"deps-{EDITION}", digest)
    print()
    done("bibliotheques installees")


def install_model() -> None:
    """Pré-télécharge le modèle « Rapide » pour que la première vidéo marche tout de suite.

    Étape facultative : si elle échoue, l'application sait encore télécharger le
    modèle elle-même au moment de transcrire, avec sa propre progression.
    """
    target = APP_DIR / "models" / MODEL_DIR_NAME
    if (target / "model.bin").exists():
        done("deja present")
        return
    script = (
        "from huggingface_hub import snapshot_download\n"
        f"snapshot_download({MODEL_REPO!r}, local_dir={str(target)!r},"
        " allow_patterns=['*.bin', '*.json', '*.txt'])\n"
    )
    print("        Telechargement du modele de transcription (environ 150 Mo)...")
    result = subprocess.run([str(PYTHON_EXE), "-c", script], cwd=str(APP_DIR))
    if result.returncode != 0 or not (target / "model.bin").exists():
        shutil.rmtree(target, ignore_errors=True)
        done("[!] indisponible : Cadence le telechargera a la premiere transcription")
        return
    done("modele « Rapide » pret")


def shortcut_places() -> list[Path]:
    desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    menu = (
        Path(os.environ.get("APPDATA", ""))
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
    )
    return [path for path in (desktop, menu) if path.is_dir()]


def install_shortcuts() -> None:
    """Copie l'exe dans l'installation et pose les raccourcis qui pointent dessus.

    Le fichier reçu finit souvent dans « Téléchargements », d'où il disparaît un
    jour. Les raccourcis visent donc la copie installée, qui, elle, reste.
    """
    current = Path(sys.executable).resolve()
    if getattr(sys, "frozen", False) and current != INSTALLED_EXE.resolve():
        try:
            shutil.copy2(current, INSTALLED_EXE)
        except OSError as error:
            done(f"[!] copie de l'exe impossible : {error}")

    target = INSTALLED_EXE if INSTALLED_EXE.exists() else current
    places = shortcut_places()
    if not places:
        done("[!] aucun emplacement de raccourci trouve")
        return

    lines = ["$shell = New-Object -ComObject WScript.Shell"]
    for place in places:
        lines += [
            f'$s = $shell.CreateShortcut("{place / (TITLE + ".lnk")}")',
            f'$s.TargetPath = "{target}"',
            f'$s.WorkingDirectory = "{target.parent}"',
            f'$s.Description = "{PLAN["nom"]} - {PLAN["resume"]}"',
            "$s.Save()",
        ]
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "; ".join(lines)],
            capture_output=True,
            timeout=60,
            creationflags=NO_WINDOW,
        )
    except Exception as error:
        done(f"[!] raccourcis non crees : {error}")
        return
    done("raccourci sur le Bureau et dans le menu Demarrer")


# ---------------------------------------------------------------------------
# Démarrage de l'application
# ---------------------------------------------------------------------------

def free_port(preferred: int, attempts: int = 20) -> int:
    for port in range(preferred, preferred + attempts):
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
                return port
            except OSError:
                continue
    return preferred


def wait_online(url: str, process: subprocess.Popen, timeout: float = 120.0) -> bool:
    """Attend la première réponse du serveur ; abandonne s'il s'est arrêté."""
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


def child_environment() -> dict[str, str]:
    """Environnement des serveurs : leur FFmpeg d'abord, et des accents lisibles.

    `app.py` cherche FFmpeg avec `shutil.which` : le placer en tête du PATH
    suffit, et celui de la machine — s'il existe — reste intact pour le reste.
    `CADENCE_YT_DIR` évite à Cadence d'aller chercher YouTube Automate dans le
    dossier personnel : ici, il est dans l'installation.
    """
    environment = dict(os.environ)
    environment["PATH"] = str(FFMPEG_DIR) + os.pathsep + environment.get("PATH", "")
    environment["PYTHONUTF8"] = "1"
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["CADENCE_YT_DIR"] = str(YT_DIR)
    return environment


def start_cadence(port: int) -> subprocess.Popen:
    return subprocess.Popen(
        [str(PYTHON_EXE), "app.py", "--host", HOST, "--port", str(port)],
        cwd=str(APP_DIR),
        env=child_environment(),
    )


def start_youtube(port: int) -> subprocess.Popen:
    """YouTube Automate se règle par variables d'environnement, pas par arguments."""
    environment = child_environment()
    environment["YTA_HOST"] = HOST
    environment["YTA_PORT"] = str(port)
    environment["YTA_NO_BROWSER"] = "1"
    return subprocess.Popen([str(PYTHON_EXE), "app.py"], cwd=str(YT_DIR), env=environment)


def run_app(open_browser: bool) -> None:
    """Démarre les services de cette édition et garde la fenêtre ouverte."""
    services: list[tuple[str, subprocess.Popen]] = []
    cadence_url = ""
    yt_url = ""

    print()
    print(f"  Demarrage de {PLAN['nom']}...")
    try:
        if PLAN["cadence"]:
            port = free_port(PORT)
            cadence_url = f"http://{HOST}:{port}"
            services.append(("Cadence", start_cadence(port)))
        if PLAN["youtube"]:
            port = free_port(YT_PORT)
            yt_url = f"http://{HOST}:{port}"
            services.append(("YouTube Automate", start_youtube(port)))
    except Exception as error:
        for _, process in services:
            stop(process)
        fail(f"{PLAN['nom']} n'a pas pu demarrer.", str(error))

    try:
        print()
        for label, process in services:
            address = cadence_url if label == "Cadence" else yt_url
            probe = f"{address}/api/health" if label == "Cadence" else address
            if not wait_online(probe, process):
                for _, other in services:
                    stop(other)
                fail(
                    f"{label} n'a pas repondu.",
                    "Les messages ci-dessus donnent la cause exacte.\n"
                    "Relancez avec l'option --reparer si le probleme persiste.",
                )
            print(f"  {label:18s}: {address}")

        # La page d'accueil dépend de l'édition : l'atelier ouvre sur l'atelier,
        # la suite sur la page de choix, à qui l'on passe l'adresse réellement
        # retenue pour YouTube Automate — le port par défaut peut être pris.
        page = str(PLAN["page"])
        landing = yt_url if not cadence_url else cadence_url + page
        if page == "/hub.html" and yt_url:
            landing = f"{cadence_url}/hub.html?yt={urllib.parse.quote(yt_url)}"

        print()
        print("  Cette fenetre EST l'application : la fermer arrete tout.")
        print()
        if open_browser and landing:
            try:
                webbrowser.open(landing)
            except Exception:
                pass

        while all(process.poll() is None for _, process in services):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for _, process in services:
            stop(process)

    if any(process.returncode not in (0, None) for _, process in services):
        print()
        print(f"  {PLAN['nom']} s'est arrete avec une erreur.")
        pause()


# ---------------------------------------------------------------------------
# Désinstallation
# ---------------------------------------------------------------------------

def uninstall() -> None:
    print("  Desinstallation.")
    print(f"  Dossier : {INSTALL_DIR}")
    print()
    print("  Les quatre editions partagent ce dossier : toutes seront retirees.")
    print("  Vos projets sont dans app\\data : ils seront supprimes aussi.")
    if input("  Taper SUPPRIMER pour confirmer : ").strip() != "SUPPRIMER":
        print("  Annule, rien n'a ete supprime.")
        pause()
        return
    for place in shortcut_places():
        for edition in EDITIONS.values():
            try:
                (place / f"{edition['nom']}.lnk").unlink(missing_ok=True)
            except OSError:
                pass
    # L'exe installé est peut-être celui qui tourne : Windows refuse alors de le
    # supprimer, et le dossier se vide autour de lui. Le reste part quand même.
    shutil.rmtree(INSTALL_DIR, ignore_errors=True)
    print("  Termine.")
    pause()


# ---------------------------------------------------------------------------

def main() -> None:
    setup_console()
    options = {argument.lower() for argument in sys.argv[1:]}

    if "--desinstaller" in options:
        banner()
        uninstall()
        return

    if "--reparer" in options:
        # Seuls les marqueurs partent : ce qui est déjà téléchargé et valide est
        # reconnu par les étapes elles-mêmes, la réparation reste donc rapide.
        shutil.rmtree(STAMP_DIR, ignore_errors=True)

    if "--maj" in options:
        # Oublie un refus précédent : la mise à jour sera reproposée.
        stamp_path("skipped").unlink(missing_ok=True)

    first_time = not (APP_DIR / "app.py").exists() or not PYTHON_EXE.exists()
    banner()
    if first_time and not confirm_install(options):
        return

    # L'ordre compte : la mise à jour passe avant les bibliothèques, pour que
    # celles d'un `requirements.txt` fraîchement mis à jour soient installées
    # dans la foulée, et avant le modèle, qu'une nouvelle version pourrait
    # vouloir ailleurs. Les étapes inutiles à cette édition sautent : YouTube
    # Automate n'encode aucune vidéo et ne transcrit rien.
    tasks: list[tuple[str, Callable[[], object]]] = [
        ("Code de l'application", install_app),
        ("Interpreteur Python", install_python),
    ]
    if PLAN["ffmpeg"]:
        tasks.append(("FFmpeg (decoupe et encodage video)", install_ffmpeg))
    if "--sans-maj" not in options:
        tasks.append(("Mise a jour", check_update))
    tasks.append(("Bibliotheques Python", install_requirements))
    if PLAN["modele"] and "--sans-modele" not in options:
        tasks.append(("Modele de transcription", install_model))
    tasks.append(("Raccourcis", install_shortcuts))

    for index, (label, task) in enumerate(tasks, start=1):
        step(index, len(tasks), label)
        task()
    shutil.rmtree(DOWNLOAD_DIR, ignore_errors=True)

    run_app(open_browser="--sans-navigateur" not in options)


if __name__ == "__main__":
    main()
