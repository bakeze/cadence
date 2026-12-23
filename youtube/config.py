"""Configuration partagée : chemins, réglages utilisateur, historique, brouillon de file."""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

VIDEO_FOLDER = BASE_DIR / "videos"
HISTORY_FILE = BASE_DIR / "uploads_history.json"
SETTINGS_FILE = BASE_DIR / "settings.json"
QUEUE_FILE = BASE_DIR / "queue_draft.json"
TOKEN_FILE = BASE_DIR / "token.json"
CLIENT_SECRET_FILE = BASE_DIR / "client_secret.json"

VIDEO_EXTENSIONS = (".mp4", ".mov", ".avi", ".mkv", ".webm")

SCOPE_UPLOAD = "https://www.googleapis.com/auth/youtube.upload"
SCOPE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"

# ------------------------------------------------------- identifiants OAuth

# Identifiant OAuth de l'application elle-même. C'est lui qui évite à chacun de
# créer un projet Google Cloud : sans lui, chaque utilisateur devait traverser
# cinq écrans de la console avant de pouvoir cliquer sur « Connecter ».
#
# Un client de type « Application de bureau » n'a pas de secret confidentiel au
# sens de Google : il est distribué avec le programme, et c'est PKCE plus le
# retour sur un port loopback qui protègent l'échange (google-auth-oauthlib
# active PKCE par défaut). Le secret ne donne accès à rien sans le consentement
# explicite de l'utilisateur dans la fenêtre Google.
#
# À renseigner une fois, par le développeur, de l'une de ces façons :
#   - variables d'environnement YTA_CLIENT_ID / YTA_CLIENT_SECRET ;
#   - fichier client_app.json à côté de ce module (non suivi par Git) ;
#   - valeurs écrites en dur dans BUILTIN_CLIENT_ID / BUILTIN_CLIENT_SECRET.
BUILTIN_CLIENT_ID = ""
BUILTIN_CLIENT_SECRET = ""

APP_CLIENT_FILE = BASE_DIR / "client_app.json"

GOOGLE_ENDPOINTS = {
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
}

DEFAULT_SETTINGS = {
    "post_hour": 8,
    "post_minute": 30,
    "interval_days": 1,
    "similar_video_id": "yM_9izyJcys",
    "description_template": "#shorts\n\n\U0001F4FA Vidéo similaire: https://youtu.be/{similar_video_id}",
    "tags": ["shorts", "viral", "motivation"],
    "category_id": "22",
    "made_for_kids": False,
    "auto_title": True,
    "show_channel_info": False,
    "delete_after_upload": True,
}

CATEGORIES = [
    ("1", "Film & Animation"), ("2", "Autos & Véhicules"), ("10", "Musique"),
    ("15", "Animaux"), ("17", "Sport"), ("19", "Voyages & Événements"),
    ("20", "Gaming"), ("22", "Blogs & Personnes"), ("23", "Comédie"),
    ("24", "Divertissement"), ("25", "Actualités & Politique"),
    ("26", "Conseils & Style"), ("27", "Éducation"),
    ("28", "Science & Technologie"), ("29", "Associations & Activisme"),
]


def _read_json(path, fallback):
    if not os.path.exists(path):
        return fallback
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return fallback


def _write_json(path, data):
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_settings():
    data = _read_json(SETTINGS_FILE, {})
    merged = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        merged.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
    return merged


def save_settings(settings):
    current = load_settings()
    current.update({k: v for k, v in settings.items() if k in DEFAULT_SETTINGS})
    _write_json(SETTINGS_FILE, current)
    return current


def load_history():
    data = _read_json(HISTORY_FILE, {})
    return data if isinstance(data, dict) else {}


def save_history(history):
    _write_json(HISTORY_FILE, history)


def load_queue():
    data = _read_json(QUEUE_FILE, {})
    return data if isinstance(data, dict) else {}


def save_queue(queue):
    _write_json(QUEUE_FILE, queue)


def _own_client_config():
    """Identifiants déposés par l'utilisateur, s'il en a déposé de valides."""
    if not CLIENT_SECRET_FILE.exists():
        return None
    data = _read_json(CLIENT_SECRET_FILE, None)
    if isinstance(data, dict) and (data.get("installed") or data.get("web")):
        return data
    return None


def _builtin_client_config():
    """Identifiants de l'application, pour une connexion sans configuration."""
    client_id = os.environ.get("YTA_CLIENT_ID", "").strip() or BUILTIN_CLIENT_ID
    client_secret = os.environ.get("YTA_CLIENT_SECRET", "").strip() or BUILTIN_CLIENT_SECRET

    if not client_id:
        data = _read_json(APP_CLIENT_FILE, None)
        if isinstance(data, dict):
            section = data.get("installed") or data.get("web") or data
            client_id = (section.get("client_id") or "").strip()
            client_secret = (section.get("client_secret") or "").strip()

    if not client_id:
        return None
    return {"installed": dict(GOOGLE_ENDPOINTS,
                              client_id=client_id,
                              client_secret=client_secret)}


def client_config():
    """Identifiants OAuth à employer : ceux de l'utilisateur d'abord, sinon ceux
    de l'application. None si aucun des deux n'est disponible."""
    return _own_client_config() or _builtin_client_config()


def auth_mode():
    """« own » : projet Google de l'utilisateur. « builtin » : celui de
    l'application. « none » : aucune connexion possible."""
    if _own_client_config() is not None:
        return "own"
    return "builtin" if _builtin_client_config() is not None else "none"


def scopes_for(settings):
    """youtube.upload seul par défaut ; readonly en plus si l'utilisateur veut voir sa chaîne."""
    if settings.get("show_channel_info"):
        return [SCOPE_UPLOAD, SCOPE_READONLY]
    return [SCOPE_UPLOAD]


def build_description(settings):
    template = settings.get("description_template") or ""
    try:
        return template.format(similar_video_id=settings.get("similar_video_id", ""))
    except (KeyError, IndexError, ValueError):
        return template


VIDEO_FOLDER.mkdir(exist_ok=True)
