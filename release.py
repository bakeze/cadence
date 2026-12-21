"""Publie une version de Cadence, et c'est elle qui déclenche les mises à jour.

    python release.py 1.1.0
    python release.py 1.1.0 -m "Rythme de publication : plusieurs clips par jour"

Pousser du code ne dérange personne : tant qu'aucune release n'est créée, les
installations existantes ne voient rien. C'est cette commande — et elle seule —
qui propose la mise à jour à tous ceux qui ont installé l'une des éditions.

Ce qu'elle enchaîne :

    1. vérifie que l'arbre de travail est propre et que le tag est libre ;
    2. écrit la nouvelle version dans `VERSION`, la commite, la tague ;
    3. pousse la branche et le tag ;
    4. fabrique les quatre installeurs et `payload.zip` ;
    5. crée la release GitHub avec les cinq fichiers.

`payload.zip` est la pièce maîtresse : les installations déjà en place ne
téléchargent que cette archive de quelques mégaoctets, pas les centaines de
mégaoctets de l'installation complète. Elle est commune aux quatre éditions.
Les exe, eux, sont pour les nouveaux venus : chacun choisit le sien.

Sans argument, affiche la version courante et la dernière publiée.
"""

from __future__ import annotations

import argparse
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

# La comparaison de versions vient de l'installeur : publier 1.9.0 après 1.10.0
# doit être refusé ici avec exactement la règle qui sera appliquée là-bas.
from installer.cadence_setup import REPO, version_tuple

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / ".build"
VERSION_FILE = ROOT / "VERSION"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    """Exécute une commande en affichant ce qui est lancé, et s'arrête si elle échoue."""
    print(f"  $ {' '.join(command)}")
    result = subprocess.run(command, cwd=str(ROOT), **kwargs)
    if result.returncode != 0:
        raise SystemExit(f"\n  Echec : {' '.join(command)}")
    return result


def capture(command: list[str]) -> str:
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def current_version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


def published_version() -> str:
    """Dernière version publiée, vue depuis GitHub."""
    return capture(["gh", "release", "view", "--json", "tagName", "--jq", ".tagName"])


def require_tools() -> None:
    if shutil.which("git") is None:
        raise SystemExit("  git est introuvable.")
    if shutil.which("gh") is None:
        raise SystemExit(
            "  gh (GitHub CLI) est introuvable.\n"
            "  Installez-le : winget install GitHub.cli\n"
            "  puis connectez-vous : gh auth login"
        )
    if subprocess.run(["gh", "auth", "status"], capture_output=True).returncode != 0:
        raise SystemExit("  gh n'est pas connecte. Lancez : gh auth login")


def require_clean_tree() -> None:
    """Refuse de publier par-dessus du travail non commité.

    Une release doit correspondre à un état du dépôt que l'on peut retrouver.
    Si des fichiers traînent, la version publiée ne serait celle de personne.
    """
    dirty = capture(["git", "status", "--porcelain", "--untracked-files=no"])
    if dirty:
        raise SystemExit(
            "  Des modifications ne sont pas commitees :\n\n"
            + "\n".join(f"    {line}" for line in dirty.splitlines())
            + "\n\n  Commitez-les d'abord, puis relancez."
        )


def default_notes(previous_tag: str) -> str:
    """Notes de version par défaut : les sujets des commits depuis le dernier tag."""
    span = f"{previous_tag}..HEAD" if previous_tag else "HEAD"
    log = capture(["git", "log", "--no-merges", "--format=- %s", span])
    return log or "- Corrections et améliorations."


def build_artifacts() -> list[Path]:
    """Fabrique les quatre exe, puis reconstruit `payload.zip` pour la release.

    `build-installer.py` supprime l'archive en fin de course — elle n'a rien à
    faire à côté des exe qui la contiennent déjà. On la refabrique ici, où elle
    sert de paquet de mise à jour, commun aux quatre éditions.
    """
    print("\n  Fabrication des installeurs...")
    builder = runpy.run_path(str(ROOT / "build-installer.py"))
    builder["main"]()

    assets = [BUILD / f"{name}.exe" for name in builder["EDITIONS"].values()]
    missing = [exe for exe in assets if not exe.exists()]
    if missing:
        raise SystemExit(f"  Non produit : {', '.join(exe.name for exe in missing)}")
    return assets + [builder["make_payload"]()]


def show_state() -> None:
    local = current_version()
    remote = published_version()
    print(f"  Version dans VERSION : {local}")
    print(f"  Derniere publiee     : {remote or 'aucune release'}")
    print()
    print("  Pour publier :  python release.py <version>")


def main() -> None:
    parser = argparse.ArgumentParser(description="Publie une version de Cadence.")
    parser.add_argument("version", nargs="?", help="Numero de version, par exemple 1.1.0")
    parser.add_argument("-m", "--notes", default="", help="Notes de version (sinon : les commits)")
    parser.add_argument(
        "--brouillon",
        action="store_true",
        help="Cree la release en brouillon : rien n'est propose tant qu'elle n'est pas publiee",
    )
    arguments = parser.parse_args()

    require_tools()
    if not arguments.version:
        show_state()
        return

    version = arguments.version.strip().lstrip("vV")
    if not VERSION_RE.match(version):
        raise SystemExit(f"  Version invalide : « {arguments.version} ». Attendu : 1.1.0")

    tag = f"v{version}"
    if capture(["git", "tag", "--list", tag]) == tag:
        raise SystemExit(f"  Le tag {tag} existe deja.")

    previous = current_version()
    if version_tuple(version) <= version_tuple(previous):
        raise SystemExit(
            f"  {version} n'est pas posterieure a la version actuelle ({previous}).\n"
            "  Les installations ne proposeraient rien."
        )

    require_clean_tree()

    previous_tag = capture(["git", "describe", "--tags", "--abbrev=0"])
    notes = arguments.notes.strip() or default_notes(previous_tag)

    print()
    print(f"  {previous}  ->  {version}")
    print()
    print("  Notes de version :")
    for line in notes.splitlines():
        print(f"    {line}")
    print()
    if input("  Publier ? [o/N] ").strip().lower() not in ("o", "oui", "y", "yes"):
        print("  Annule, rien n'a ete publie.")
        return

    print()
    VERSION_FILE.write_text(version, encoding="utf-8")
    run(["git", "add", "--", "VERSION"])
    run(["git", "commit", "-m", f"Version {version}"])
    run(["git", "tag", "-a", tag, "-m", f"Version {version}"])
    run(["git", "push", "--follow-tags"])

    assets = build_artifacts()

    print("\n  Publication de la release...")
    command = ["gh", "release", "create", tag]
    command += [str(asset) for asset in assets]
    command += ["--title", f"Cadence {version}", "--notes", notes]
    if arguments.brouillon:
        command.append("--draft")
    run(command)

    print()
    print(f"  Publie : {tag}")
    if arguments.brouillon:
        print("  Brouillon : rien n'est propose tant que vous ne l'avez pas publiee sur GitHub.")
    else:
        print("  Au prochain demarrage, les installations existantes proposeront la mise a jour.")
    print()
    print("  Liens permanents, a partager tels quels :")
    for asset in assets:
        print(f"    https://github.com/{REPO}/releases/latest/download/{asset.name}")


if __name__ == "__main__":
    main()
