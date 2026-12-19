"""Réglages de l'application, gardés hors du code.

Un seul fichier, `data/settings.json`, à côté des projets. Le dossier `data/`
est déjà exclu de Git, donc rien de ce qui est écrit ici ne part dans un dépôt.
Le fichier ne contient que ce que l'utilisateur y met depuis l'interface — pour
l'instant la clé d'API Claude, qui sert à l'affinage des clips.

Même logique que le `config.py` de YouTube Automate, à côté : un dictionnaire
de valeurs par défaut, une lecture tolérante, une écriture atomique.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULT_SETTINGS: dict[str, Any] = {
    # Clé d'API Anthropic. Vide par défaut : sans elle, l'affinage des clips par
    # Claude reste désactivé et tout le reste de l'application fonctionne.
    "anthropic_api_key": "",
    # Modèle utilisé pour l'affinage. Modifiable à la main dans le fichier.
    "refine_model": "claude-opus-5",
}

# Les clés d'API Anthropic commencent toutes ainsi : on s'en sert pour prévenir
# d'une faute de copier-coller, pas pour refuser la valeur.
KEY_PREFIX = "sk-ant-"


def _read() -> dict[str, Any]:
    if not SETTINGS_FILE.exists():
        return {}
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def load() -> dict[str, Any]:
    """Réglages complets : les valeurs par défaut, écrasées par le fichier."""
    merged = dict(DEFAULT_SETTINGS)
    stored = _read()
    for key in DEFAULT_SETTINGS:
        value = stored.get(key)
        if isinstance(value, str):
            merged[key] = value.strip()
    return merged


def save(changes: dict[str, Any]) -> dict[str, Any]:
    """Écrit les réglages reconnus et rend l'état complet après écriture."""
    current = load()
    for key in DEFAULT_SETTINGS:
        if key in changes:
            current[key] = str(changes[key] or "").strip()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(SETTINGS_FILE)
    try:
        # Le fichier contient une clé d'API : on le réserve à son propriétaire.
        # Sans effet réel sur Windows, mais correct si le dossier est copié.
        SETTINGS_FILE.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    return current


def anthropic_key() -> tuple[str, str]:
    """Clé d'API à utiliser, et d'où elle vient.

    Le fichier l'emporte sur l'environnement : si l'utilisateur vient de coller
    une clé dans l'interface, c'est elle qui doit servir, même si un ancien
    `ANTHROPIC_API_KEY` traîne dans la session.
    """
    stored = load().get("anthropic_api_key") or ""
    if stored:
        return stored, "settings"
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        value = (os.environ.get(name) or "").strip()
        if value:
            return value, name
    return "", ""


def mask(key: str) -> str:
    """Forme affichable d'une clé : de quoi la reconnaître, pas de quoi s'en servir."""
    key = (key or "").strip()
    if not key:
        return ""
    if len(key) <= 12:
        return "•" * len(key)
    return f"{key[:10]}…{key[-4:]}"


def public() -> dict[str, Any]:
    """État des réglages pour l'interface : jamais la clé en clair."""
    key, source = anthropic_key()
    return {
        "anthropic_key_set": bool(key),
        "anthropic_key_masked": mask(key),
        "anthropic_key_source": source,
        "refine_model": load().get("refine_model") or DEFAULT_SETTINGS["refine_model"],
        "settings_file": str(SETTINGS_FILE),
    }
