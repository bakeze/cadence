"""Pont entre Cadence et YouTube Automate.

YouTube Automate tourne déjà à côté (port 8787) et sait tout faire : OAuth
Google, file d'attente, calcul des dates, envoi en privé avec publication
programmée. Il n'y a donc rien à réécrire — il faut juste lui passer les clips.

Le transfert tient en trois gestes : copier le MP4 dans son dossier `videos/`,
lui demander de rafraîchir sa file, puis écrire sur chaque entrée le titre, la
description, les tags et la date de publication calculés par Cadence.

Tout passe par son API HTTP locale, avec la bibliothèque standard : Cadence n'a
pas à connaître ses dépendances, ni à importer son code.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DEFAULT_PORT = int(os.environ.get("CADENCE_YT_PORT") or 8787)
TIMEOUT = 20.0

# Bornes de la journée de publication, quand plusieurs clips la partagent.
DAILY_END_HOUR = 21
MIN_GAP_MINUTES = 30
# Au-delà, l'étalement n'a plus de sens : la journée ne tient pas tant de clips.
MAX_PER_DAY = 10


class PublishError(RuntimeError):
    """Problème de transfert, avec un message destiné à l'utilisateur.

    `status_code` porte le code HTTP quand le service a bien répondu : un 500
    veut dire qu'il tourne mais qu'il va mal, ce qui n'appelle pas le même
    message qu'une absence de réponse.
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


# ---------------------------------------------------------------------------
# Localisation du service
# ---------------------------------------------------------------------------


def locate(root: Path | None = None) -> Path | None:
    """Retrouve le dossier de YouTube Automate, comme le fait le lanceur."""
    candidates: list[Path] = []
    configured = os.environ.get("CADENCE_YT_DIR")
    if configured:
        candidates.append(Path(configured))
    home = os.environ.get("USERPROFILE") or os.environ.get("HOME")
    if home:
        candidates.append(Path(home) / "Youtube_Automate")
    if root is not None:
        candidates.append(root.parent / "Youtube_Automate")
    for candidate in candidates:
        if (candidate / "app.py").exists():
            return candidate
    return None


def _call(port: int, path: str, payload: Any = None, method: str | None = None) -> Any:
    url = f"http://127.0.0.1:{port}{path}"
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise PublishError(
                "YouTube Automate demande un mot de passe. Ouvrez son interface "
                "et connectez-vous, puis réessayez.",
                error.code,
            ) from error
        detail = ""
        try:
            detail = json.loads(error.read().decode("utf-8", "replace")).get("detail", "")
        except Exception:
            pass
        raise PublishError(
            f"YouTube Automate a répondu {error.code}. {detail}".strip(), error.code
        ) from error
    except urllib.error.URLError as error:
        raise PublishError(
            "YouTube Automate ne répond pas. Vérifiez qu'il est démarré "
            f"(http://127.0.0.1:{port})."
        ) from error
    return json.loads(body) if body.strip() else {}


def status(root: Path | None = None, port: int = DEFAULT_PORT) -> dict[str, Any]:
    """État du service : présent ? démarré ? chaîne connectée ?"""
    folder = locate(root)
    state: dict[str, Any] = {
        "installed": folder is not None,
        "folder": str(folder) if folder else "",
        "port": port,
        "url": f"http://127.0.0.1:{port}",
        "running": False,
        # `ready` : l'état a pu être lu, le transfert est donc possible.
        "ready": False,
        "connected": False,
        "queued": 0,
        "next_slot": "",
        "reason": "",
    }
    if folder is None:
        state["reason"] = (
            "Le dossier YouTube Automate est introuvable. Placez-le dans votre "
            "dossier personnel, ou indiquez son chemin avec CADENCE_YT_DIR."
        )
        return state

    try:
        remote = _call(port, "/api/state")
    except PublishError as error:
        # Une réponse HTTP, même en erreur, prouve que le service écoute :
        # l'utilisateur doit aller voir son interface, pas le démarrer.
        state["running"] = error.status_code is not None
        state["reason"] = str(error)
        if state["running"]:
            state["reason"] += " Ouvrez son interface pour voir ce qui bloque."
        return state

    state["running"] = True
    state["ready"] = True
    account = remote.get("account") or {}
    state["connected"] = bool(account.get("connected"))
    state["queued"] = len(remote.get("queue") or [])
    state["next_slot"] = str(remote.get("next_slot") or "")
    settings = remote.get("settings") or {}
    state["post_hour"] = int(settings.get("post_hour", 8))
    state["post_minute"] = int(settings.get("post_minute", 30))
    state["interval_days"] = int(settings.get("interval_days", 1))
    if not state["connected"]:
        state["reason"] = (
            "La chaîne YouTube n'est pas connectée. Ouvrez YouTube Automate et "
            "cliquez sur « Connecter mon compte YouTube »."
        )
    return state


# ---------------------------------------------------------------------------
# Noms de fichiers
# ---------------------------------------------------------------------------


def safe_filename(title: str, fallback: str, taken: set[str]) -> str:
    """Nom de fichier lisible, sans accent ni caractère interdit, et unique."""
    folded = unicodedata.normalize("NFKD", title or "")
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    folded = re.sub(r"[^A-Za-z0-9 _-]+", " ", folded)
    folded = re.sub(r"\s+", " ", folded).strip()
    stem = (folded or fallback)[:60].strip() or fallback

    name = f"{stem}.mp4"
    counter = 2
    while name.lower() in {item.lower() for item in taken}:
        name = f"{stem} ({counter}).mp4"
        counter += 1
    taken.add(name)
    return name


# ---------------------------------------------------------------------------
# Transfert
# ---------------------------------------------------------------------------


def _parse_slot(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed


def day_offsets(per_day: int, start_minutes: int) -> list[int]:
    """Décalages en minutes des clips d'une même journée, depuis la première heure.

    Les clips d'une journée s'étalent jusqu'à `DAILY_END_HOUR` plutôt que de
    partir toutes les N heures : publier à 8 h 30 puis à 2 h du matin ne sert
    personne. Quand la fin de journée est trop proche — ou déjà passée — on
    retombe sur un écart plancher, quitte à déborder sur la soirée.
    """
    if per_day <= 1:
        return [0]
    room = DAILY_END_HOUR * 60 - start_minutes
    gap = max(MIN_GAP_MINUTES, room // (per_day - 1)) if room > 0 else MIN_GAP_MINUTES
    return [gap * index for index in range(per_day)]


def schedule_slots(
    count: int,
    start: str | None,
    hour: int,
    minute: int,
    interval_days: int,
    per_day: int = 1,
) -> list[str]:
    """Dates de publication : `per_day` clips par journée, tous les `interval_days`.

    Les deux réglages se combinent — « 3 clips par jour, tous les 2 jours » est
    aussi valide que « 1 clip tous les 5 jours ». Dans une journée, les clips
    sont étalés par `day_offsets`.

    Les heures sont écrites en heure locale : YouTube Automate les convertit
    lui-même en UTC au moment de l'envoi.
    """
    first = _parse_slot(start)
    if first is None:
        first = datetime.now() + timedelta(days=1)
    first = first.replace(hour=max(0, min(23, hour)), minute=max(0, min(59, minute)), second=0, microsecond=0)
    step = max(1, int(interval_days))
    slots_per_day = max(1, int(per_day))
    offsets = day_offsets(slots_per_day, first.hour * 60 + first.minute)

    moments: list[str] = []
    for index in range(count):
        day, position = divmod(index, slots_per_day)
        moment = first + timedelta(days=step * day, minutes=offsets[position])
        moments.append(moment.strftime("%Y-%m-%dT%H:%M:%S"))
    return moments


def send(
    items: list[dict[str, Any]],
    root: Path | None = None,
    port: int = DEFAULT_PORT,
    start: str | None = None,
    hour: int | None = None,
    minute: int | None = None,
    interval_days: int | None = None,
    per_day: int | None = None,
) -> dict[str, Any]:
    """Copie les clips chez YouTube Automate et programme leur publication.

    Chaque entrée de `items` attend `path` (le MP4 exporté), `title`,
    `description` et `tags`. Rien n'est supprimé côté Cadence : l'export reste
    dans le projet, c'est la copie qui part dans la file.
    """
    state = status(root, port)
    if not state["ready"]:
        raise PublishError(state["reason"] or "YouTube Automate n'est pas prêt.")

    folder = Path(state["folder"])
    videos = folder / "videos"
    videos.mkdir(parents=True, exist_ok=True)

    taken = {item.name for item in videos.iterdir() if item.is_file()}
    slots = schedule_slots(
        len(items),
        start or state.get("next_slot"),
        state.get("post_hour", 8) if hour is None else hour,
        state.get("post_minute", 30) if minute is None else minute,
        state.get("interval_days", 1) if interval_days is None else interval_days,
        # Notion propre à Cadence : YouTube Automate n'a pas ce réglage, donc
        # pas de valeur distante à reprendre — un clip par jour par défaut.
        1 if per_day is None else per_day,
    )

    copied: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        source = Path(item["path"])
        if not source.exists():
            raise PublishError(f"Le fichier exporté est introuvable : {source.name}")
        name = safe_filename(str(item.get("title") or ""), f"clip-{index + 1}", taken)
        shutil.copy2(source, videos / name)
        copied.append({**item, "filename": name, "publish_at": slots[index]})

    # La file se construit à partir du dossier : on la rafraîchit une fois les
    # fichiers en place, puis on écrase les métadonnées générées par défaut.
    _call(port, "/api/queue/refresh", payload={})

    written: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for item in copied:
        tags = [str(tag).lstrip("#") for tag in (item.get("tags") or []) if str(tag).strip()]
        try:
            _call(
                port,
                f"/api/queue/item/{urllib.parse.quote(item['filename'])}",
                payload={
                    "title": str(item.get("title") or "")[:100],
                    "description": str(item.get("description") or "")[:4800],
                    "tags": tags[:30],
                    "publish_at": item["publish_at"],
                    "enabled": True,
                },
            )
        except PublishError as error:
            failed.append({"filename": item["filename"], "error": str(error)})
            continue
        written.append(
            {
                "filename": item["filename"],
                "title": item.get("title"),
                "publish_at": item["publish_at"],
            }
        )

    return {
        "sent": written,
        "failed": failed,
        "url": state["url"],
        "connected": state["connected"],
        "folder": str(videos),
    }
