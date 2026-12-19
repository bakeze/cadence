from __future__ import annotations

import argparse
import gc
import json
import math
import os
import re
import shutil
import struct
import socket
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    abort,
    jsonify,
    request,
    send_file,
    send_from_directory,
)
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

import config
import encoder
import pipeline
import publish
import reframe
import viral

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"


def read_version() -> str:
    """Version courante, lue dans le fichier `VERSION` à la racine.

    Ce fichier est la source unique de vérité : `release.py` l'incrémente et
    publie le tag correspondant, l'installeur le compare à la dernière version
    publiée sur GitHub pour proposer la mise à jour. Le repli laisse
    l'application démarrable si le fichier manque.
    """
    try:
        return (BASE_DIR / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


VERSION = read_version()

for folder in (DATA_DIR, PROJECTS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".webm",
    ".avi",
    ".m4v",
    ".mpeg",
    ".mpg",
}
MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024  # 4 GB
MAX_CUES = 5000
PROJECT_ID_RE = re.compile(r"^[a-f0-9]{12}$")

LANGUAGES = {
    "auto": "Détection automatique",
    "fr": "Français",
    "en": "Anglais",
    "es": "Espagnol",
    "de": "Allemand",
    "it": "Italien",
    "pt": "Portugais",
    "nl": "Néerlandais",
    "ar": "Arabe",
    "zh": "Chinois",
    "ja": "Japonais",
    "ko": "Coréen",
    "ru": "Russe",
    "hi": "Hindi",
    "tr": "Turc",
    "pl": "Polonais",
}

MODELS = {
    "base": {
        "label": "Rapide",
        "description": "Idéal pour les vidéos courtes",
        "repo": "Systran/faster-whisper-base",
    },
    "small": {
        "label": "Précis",
        "description": "Meilleure précision, un peu plus lent",
        "repo": "Systran/faster-whisper-small",
    },
}

EFFECTS = {
    "none": "Original",
    "bw": "Noir & blanc",
    "sepia": "Sépia",
    "cinema": "Cinéma",
    "cool": "Froid",
    "warm": "Chaud",
}

QUALITIES = {
    "fast": {"label": "Rapide", "crf": 23, "preset": "veryfast"},
    "balanced": {"label": "Équilibré", "crf": 20, "preset": "medium"},
    "high": {"label": "Haute qualité", "crf": 17, "preset": "slow"},
    "max": {"label": "Maximale", "crf": 14, "preset": "slow"},
}

# Codecs audio que MP4 accepte tels quels : on les recopie sans ré-encoder.
AUDIO_PASSTHROUGH = {"aac", "mp3", "ac3", "eac3", "alac"}

FONTS_DIR = WEB_DIR / "fonts"

# Les polices « display » sont livrées avec l'application (dossier web/fonts).
# Leur famille interne est préfixée « Cadence » : sans ce préfixe, FFmpeg
# chargerait la police du même nom installée sur la machine (Montserrat, Anton,
# Bebas Neue…) et l'export ne ressemblerait plus à l'aperçu du navigateur.
FONTS = [
    {"name": "Cadence Lilita One", "label": "Lilita One", "kind": "Display · signature", "file": "Lilita-One.ttf"},
    {"name": "Cadence Anton", "label": "Anton", "kind": "Display · condensé", "file": "Anton.ttf"},
    {"name": "Cadence Bangers", "label": "Bangers", "kind": "Display · comic", "file": "Bangers.ttf"},
    {"name": "Cadence Luckiest Guy", "label": "Luckiest Guy", "kind": "Display · cartoon", "file": "Luckiest-Guy.ttf"},
    {"name": "Cadence Archivo Black", "label": "Archivo Black", "kind": "Display · bloc", "file": "Archivo-Black.ttf"},
    {"name": "Cadence Poppins", "label": "Poppins", "kind": "Géométrique · extra bold", "file": "Poppins-ExtraBold.ttf"},
    {"name": "Cadence Montserrat", "label": "Montserrat", "kind": "Sans · extra bold", "file": "Montserrat-ExtraBold.ttf"},
    {"name": "Cadence Permanent Marker", "label": "Permanent Marker", "kind": "Manuscrit · marqueur", "file": "Permanent-Marker.ttf"},
    {"name": "Cadence Bebas Neue", "label": "Bebas Neue", "kind": "Condensée · titres", "file": "Bebas-Neue.ttf"},
    {"name": "Cadence Inter", "label": "Inter", "kind": "Grotesque · sous-titres", "file": "Inter-SemiBold.ttf"},
    {"name": "Cadence Playfair", "label": "Playfair italique", "kind": "Serif · accent", "file": "Playfair-Italic.ttf"},
    {"name": "Segoe UI", "label": "Segoe UI", "kind": "Sans moderne"},
    {"name": "Arial", "label": "Arial", "kind": "Sans classique"},
    {"name": "Bahnschrift", "label": "Bahnschrift", "kind": "Sans condensé"},
    {"name": "Impact", "label": "Impact", "kind": "Titre percutant"},
    {"name": "Arial Black", "label": "Arial Black", "kind": "Titre très épais"},
    {"name": "Trebuchet MS", "label": "Trebuchet", "kind": "Sans chaleureux"},
    {"name": "Verdana", "label": "Verdana", "kind": "Sans lisible"},
    {"name": "Calibri", "label": "Calibri", "kind": "Sans doux"},
    {"name": "Georgia", "label": "Georgia", "kind": "Serif éditorial"},
    {"name": "Palatino Linotype", "label": "Palatino", "kind": "Serif classique"},
    {"name": "Courier New", "label": "Courier", "kind": "Mono créatif"},
    {"name": "Consolas", "label": "Consolas", "kind": "Mono technique"},
]
BUNDLED_FONTS = {f["name"]: f["file"] for f in FONTS if f.get("file")}

# Anciens projets : les polices livrées ont été renommées.
FONT_ALIASES = {
    label: f"Cadence {label}"
    for label in (
        "Lilita One",
        "Anton",
        "Bangers",
        "Luckiest Guy",
        "Archivo Black",
        "Poppins",
        "Montserrat",
        "Permanent Marker",
        "Bebas Neue",
        "Inter",
        "Playfair",
    )
}

# libass dimensionne une police pour que (usWinAscent + usWinDescent) occupe la
# taille demandée, alors que le navigateur dimensionne le cadratin. Sans cette
# correction, le texte exporté est 10 à 40 % plus petit que dans l'aperçu.
SYSTEM_FONT_SCALES = {
    "Segoe UI": 1.3301,
    "Arial": 1.1172,
    "Bahnschrift": 1.2002,
    "Impact": 1.2197,
    "Arial Black": 1.4102,
    "Trebuchet MS": 1.1611,
    "Verdana": 1.2153,
    "Calibri": 1.2207,
    "Georgia": 1.1362,
    "Palatino Linotype": 1.3491,
    "Courier New": 1.1328,
    "Consolas": 1.1709,
}
_FONT_SCALE_CACHE: dict[str, float] = {}


def font_size_correction(font_name: str) -> float:
    """Facteur à appliquer à la taille ASS pour retrouver la taille de l'aperçu."""
    if font_name in _FONT_SCALE_CACHE:
        return _FONT_SCALE_CACHE[font_name]
    scale = SYSTEM_FONT_SCALES.get(font_name, 1.0)
    filename = BUNDLED_FONTS.get(font_name)
    if filename:
        path = FONTS_DIR / filename
        try:
            raw = path.read_bytes()
            count = struct.unpack(">H", raw[4:6])[0]
            tables = {}
            for index in range(count):
                offset = 12 + index * 16
                tag = raw[offset : offset + 4].decode("latin-1")
                tables[tag] = struct.unpack(">I", raw[offset + 8 : offset + 12])[0]
            upm = struct.unpack(">H", raw[tables["head"] + 18 : tables["head"] + 20])[0]
            win_ascent, win_descent = struct.unpack(
                ">HH", raw[tables["OS/2"] + 74 : tables["OS/2"] + 78]
            )
            if upm and (win_ascent + win_descent):
                scale = (win_ascent + win_descent) / upm
        except Exception:  # pragma: no cover - police illisible
            scale = 1.0
    _FONT_SCALE_CACHE[font_name] = scale
    return scale
FONT_NAMES = {f["name"] for f in FONTS}

DEFAULT_STYLE = {
    "font": "Cadence Lilita One",
    "size": 86,
    "color": "#FFFFFF",
    "outline": 7,
    "outline_color": "#000000",
    "shadow": 3,
    "background": 0,
    "bg_color": "#000000",
    "position": "bottom",
    "position_x": 50,
    "position_y": 75,
    "margin_v": 170,
    "caption_animation": "pop",
    "bold": False,
    "italic": False,
    "uppercase": True,
    "letter_spacing": 0,
    "word_highlight": True,
    "highlight_mode": "box",
    "highlight_color": "#ED3D5B",
    "highlight_text_color": "#FFFFFF",
    "max_words": 3,
    "glow": 0,
    "max_width": 86,
    "emphasis_color": "#F186AC",
    "emphasis_scale": 128,
    "script_font": "Cadence Playfair",
}

HIGHLIGHT_MODES = {"box", "color", "none"}
CAPTION_ANIMATIONS = {"none", "pop", "fade", "slide", "bounce", "shake"}

DEFAULT_PROJECT = {
    "cues": [],
    "style": DEFAULT_STYLE,
    "effect": "none",
    "quality": "balanced",
    "detected_language": None,
    # « video » : importé à la main. « source » : vidéo longue à découper.
    # « clip » : passage vertical produit par l'atelier de clips.
    "kind": "video",
    "clips": [],
    "clip_children": [],
}

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
app.config["JSON_SORT_KEYS"] = False
app.json.ensure_ascii = False
app.json.sort_keys = False

# ---------------------------------------------------------------------------
# Process helpers
# ---------------------------------------------------------------------------


def utc_now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def run_process(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def ffmpeg(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return run_process([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], cwd=cwd)


def ffprobe_json(path: Path) -> dict[str, Any]:
    result = run_process(
        [
            FFPROBE,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Impossible d'analyser la vidéo.")
    return json.loads(result.stdout or "{}")


def parse_fps(value: str | None) -> float:
    if not value:
        return 30.0
    try:
        if "/" in value:
            num, den = value.split("/", 1)
            return round(float(num) / float(den or 1), 2) if float(den or 1) else 30.0
        return round(float(value), 2)
    except (TypeError, ValueError, ZeroDivisionError):
        return 30.0


def probe_media(path: Path) -> dict[str, Any]:
    data = ffprobe_json(path)
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        raise RuntimeError("Le fichier ne contient aucune piste vidéo.")

    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    rotation = 0
    for side in video.get("side_data_list") or []:
        if "rotation" in side:
            try:
                rotation = int(float(side["rotation"]))
            except (TypeError, ValueError):
                rotation = 0
    if abs(rotation) % 180 == 90:
        width, height = height, width

    duration = 0.0
    for raw in (data.get("format", {}).get("duration"), video.get("duration")):
        try:
            duration = float(raw)
            break
        except (TypeError, ValueError):
            continue

    return {
        "duration": round(max(0.0, duration), 3),
        "width": width,
        "height": height,
        "pix_fmt": video.get("pix_fmt") or "",
        "color_space": video.get("color_space") or "",
        "color_primaries": video.get("color_primaries") or "",
        "color_transfer": video.get("color_transfer") or "",
        "fps": parse_fps(video.get("avg_frame_rate") or video.get("r_frame_rate")),
        "video_codec": video.get("codec_name") or "inconnu",
        "has_audio": audio is not None,
        "audio_codec": (audio or {}).get("codec_name"),
        "size": int(data.get("format", {}).get("size") or path.stat().st_size),
        "rotation": rotation,
    }


def make_thumbnail(source: Path, target: Path, duration: float) -> bool:
    stamp = min(max(duration * 0.18, 0.2), max(duration - 0.1, 0.2))
    for attempt in (stamp, 0.0):
        result = ffmpeg(
            [
                "-ss",
                f"{max(0.0, attempt):.3f}",
                "-i",
                str(source),
                "-frames:v",
                "1",
                "-vf",
                "scale=720:-2",
                "-q:v",
                "3",
                "-update",
                "1",
                str(target),
            ]
        )
        if result.returncode == 0 and target.exists() and target.stat().st_size > 0:
            return True
    return False


def make_waveform(source: Path, target: Path, has_audio: bool) -> bool:
    if not has_audio:
        return False
    result = ffmpeg(
        [
            "-t",
            "1800",
            "-i",
            str(source),
            "-filter_complex",
            "aformat=channel_layouts=mono,showwavespic=s=1600x140:colors=0xD7FF4F",
            "-frames:v",
            "1",
            "-update",
            "1",
            str(target),
        ]
    )
    if result.returncode == 0 and target.exists() and target.stat().st_size > 0:
        return True
    result = ffmpeg(
        [
            "-t",
            "1800",
            "-i",
            str(source),
            "-filter_complex",
            "aformat=channel_layouts=mono,showwavespic=s=1600x140:colors=white",
            "-frames:v",
            "1",
            "-update",
            "1",
            str(target),
        ]
    )
    return result.returncode == 0 and target.exists() and target.stat().st_size > 0


def ensure_audio(project: dict[str, Any], project_dir: Path) -> Path:
    target = project_dir / "audio.wav"
    if target.exists() and target.stat().st_size > 1000:
        return target
    source = project_dir / project["source_file"]
    result = ffmpeg(
        [
            "-i",
            str(source),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(target),
        ]
    )
    if result.returncode != 0 or not target.exists():
        raise RuntimeError(
            "Impossible d'extraire l'audio de cette vidéo. Vérifiez qu'elle contient bien une piste son."
        )
    return target


# ---------------------------------------------------------------------------
# Project persistence
# ---------------------------------------------------------------------------


def project_dir(project_id: str) -> Path:
    if not PROJECT_ID_RE.match(project_id):
        abort(404)
    return PROJECTS_DIR / project_id


def load_project(project_id: str) -> dict[str, Any]:
    folder = project_dir(project_id)
    path = folder / "project.json"
    if not path.exists():
        abort(404)
    try:
        project = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        abort(500)
    for key, value in DEFAULT_PROJECT.items():
        # Les valeurs par défaut muables sont copiées : sans ça, tous les
        # projets chargés partageraient la même liste de clips.
        project.setdefault(key, value.copy() if isinstance(value, (dict, list)) else value)
    project["id"] = project_id
    project["style"] = sanitize_style(project.get("style"))
    project["cues"] = [normalize_cue(c, i) for i, c in enumerate(project.get("cues") or [])]
    if project.get("effect") not in EFFECTS:
        project["effect"] = "none"
    if project.get("quality") not in QUALITIES:
        project["quality"] = "balanced"
    return project


def save_project(project: dict[str, Any]) -> None:
    folder = project_dir(project["id"])
    folder.mkdir(parents=True, exist_ok=True)
    project["updated_at"] = utc_now()
    project["cue_count"] = len(project.get("cues") or [])
    tmp = folder / "project.json.tmp"
    tmp.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(folder / "project.json")


def serialize_project(project: dict[str, Any], full: bool = True) -> dict[str, Any]:
    folder = PROJECTS_DIR / project["id"]
    data: dict[str, Any] = {
        "id": project["id"],
        "name": project.get("name") or "Vidéo sans titre",
        "original_name": project.get("original_name"),
        "kind": project.get("kind") or "video",
        "parent_id": project.get("parent_id") or "",
        "source_url": project.get("source_url") or "",
        "clip_count": len(project.get("clips") or []),
        "child_count": len(project.get("clip_children") or []),
        "video": video_fetch_state(project),
        "duration": project.get("duration", 0),
        "width": project.get("width", 0),
        "height": project.get("height", 0),
        "fps": project.get("fps", 30),
        "size": project.get("size", 0),
        "has_audio": bool(project.get("has_audio")),
        "detected_language": project.get("detected_language"),
        "created_at": project.get("created_at"),
        "updated_at": project.get("updated_at"),
        "cue_count": len(project.get("cues") or []),
        "effect": project.get("effect", "none"),
        "quality": project.get("quality", "balanced"),
        "video_url": f"/api/projects/{project['id']}/media",
        "thumbnail_url": f"/api/projects/{project['id']}/thumbnail?v={int(time.time())}",
        "waveform_url": f"/api/projects/{project['id']}/waveform?v={int(time.time())}",
        "srt_url": f"/api/projects/{project['id']}/subtitles.srt",
        "has_thumbnail": (folder / "thumbnail.jpg").exists(),
        "has_waveform": (folder / "waveform.png").exists(),
    }
    if full:
        data["cues"] = project.get("cues") or []
        data["style"] = project.get("style") or DEFAULT_STYLE
        exports_dir = folder / "exports"
        exports = []
        if exports_dir.exists():
            exports = sorted(
                (
                    {
                        "filename": item.name,
                        "size": item.stat().st_size,
                        "created_at": datetime.utcfromtimestamp(
                            item.stat().st_mtime
                        ).isoformat()
                        + "Z",
                        "url": f"/api/projects/{project['id']}/exports/{item.name}",
                    }
                    for item in exports_dir.glob("*.mp4")
                ),
                key=lambda item: item["created_at"],
                reverse=True,
            )
        data["exports"] = exports
    return data


# ---------------------------------------------------------------------------
# Validation / subtitle model
# ---------------------------------------------------------------------------


def boolean(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return default


def clamp_number(value: Any, low: float, high: float, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return min(high, max(low, number))


def sanitize_hex(value: Any, default: str) -> str:
    if isinstance(value, str):
        value = value.strip()
        if re.match(r"^#[0-9a-fA-F]{6}$", value):
            return value.upper()
    return default


def sanitize_style(raw: Any) -> dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    style = dict(DEFAULT_STYLE)
    font = raw.get("font")
    font = FONT_ALIASES.get(font, font)
    if font in FONT_NAMES:
        style["font"] = font
    style["size"] = int(round(clamp_number(raw.get("size"), 24, 280, DEFAULT_STYLE["size"])))
    style["color"] = sanitize_hex(raw.get("color"), DEFAULT_STYLE["color"])
    style["outline_color"] = sanitize_hex(
        raw.get("outline_color"), DEFAULT_STYLE["outline_color"]
    )
    style["bg_color"] = sanitize_hex(raw.get("bg_color"), DEFAULT_STYLE["bg_color"])
    style["outline"] = round(clamp_number(raw.get("outline"), 0, 10, DEFAULT_STYLE["outline"]), 1)
    style["shadow"] = round(clamp_number(raw.get("shadow"), 0, 10, DEFAULT_STYLE["shadow"]), 1)
    style["background"] = int(
        round(clamp_number(raw.get("background"), 0, 95, DEFAULT_STYLE["background"]))
    )
    style["margin_v"] = int(
        round(clamp_number(raw.get("margin_v"), 0, 800, DEFAULT_STYLE["margin_v"]))
    )
    style["letter_spacing"] = round(
        clamp_number(raw.get("letter_spacing"), -20, 40, DEFAULT_STYLE["letter_spacing"]), 1
    )
    position = raw.get("position")
    style["position"] = position if position in {"bottom", "center", "top", "free"} else "bottom"
    style["position_x"] = round(clamp_number(raw.get("position_x"), 0, 100, DEFAULT_STYLE["position_x"]), 2)
    style["position_y"] = round(clamp_number(raw.get("position_y"), 0, 100, DEFAULT_STYLE["position_y"]), 2)
    animation = str(raw.get("caption_animation") or "none")
    style["caption_animation"] = animation if animation in CAPTION_ANIMATIONS else "none"
    for key in ("bold", "italic", "uppercase"):
        style[key] = boolean(raw.get(key), DEFAULT_STYLE[key])
    style["word_highlight"] = boolean(raw.get("word_highlight"), DEFAULT_STYLE["word_highlight"])
    style["highlight_color"] = sanitize_hex(raw.get("highlight_color"), DEFAULT_STYLE["highlight_color"])
    style["highlight_text_color"] = sanitize_hex(
        raw.get("highlight_text_color"), DEFAULT_STYLE["highlight_text_color"]
    )
    mode = str(raw.get("highlight_mode") or DEFAULT_STYLE["highlight_mode"])
    style["highlight_mode"] = mode if mode in HIGHLIGHT_MODES else DEFAULT_STYLE["highlight_mode"]
    style["max_words"] = int(round(clamp_number(raw.get("max_words"), 1, 20, DEFAULT_STYLE["max_words"])))
    style["glow"] = round(clamp_number(raw.get("glow"), 0, 20, DEFAULT_STYLE["glow"]), 1)
    style["max_width"] = int(round(clamp_number(raw.get("max_width"), 30, 100, DEFAULT_STYLE["max_width"])))
    style["emphasis_color"] = sanitize_hex(raw.get("emphasis_color"), DEFAULT_STYLE["emphasis_color"])
    style["emphasis_scale"] = int(
        round(clamp_number(raw.get("emphasis_scale"), 100, 220, DEFAULT_STYLE["emphasis_scale"]))
    )
    script_font = FONT_ALIASES.get(raw.get("script_font"), raw.get("script_font"))
    style["script_font"] = script_font if script_font in FONT_NAMES else DEFAULT_STYLE["script_font"]
    return style


def normalize_cue(raw: Any, index: int = 0) -> dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    try:
        start = max(0.0, float(raw.get("start", 0)))
    except (TypeError, ValueError):
        start = 0.0
    try:
        end = float(raw.get("end", start + 2.5))
    except (TypeError, ValueError):
        end = start + 2.5
    if end <= start:
        end = start + 0.4
    text = str(raw.get("text") or "").replace("\r", "").strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    cue_id = str(raw.get("id") or "")
    if not re.match(r"^[A-Za-z0-9_-]{1,40}$", cue_id):
        cue_id = f"c{uuid.uuid4().hex[:9]}"
    normalized = {
        "id": cue_id,
        "start": round(start, 3),
        "end": round(end, 3),
        "text": text,
    }
    raw_words = raw.get("words")
    if isinstance(raw_words, list) and raw_words:
        words = []
        for word in raw_words[:300]:
            if not isinstance(word, dict):
                continue
            word_text = str(word.get("text") or "").strip()
            if not word_text or len(word_text) > 100:
                continue
            word_start = clamp_number(word.get("start"), start, end, start)
            word_end = clamp_number(word.get("end"), word_start, end, word_start)
            if word_end <= word_start:
                continue
            words.append({"text": word_text, "start": round(word_start, 3), "end": round(word_end, 3)})
        if words:
            normalized["words"] = words
    return normalized


def sort_and_clean_cues(
    cues: list[dict[str, Any]], drop_empty: bool = True
) -> list[dict[str, Any]]:
    selected = (
        [cue for cue in cues if str(cue.get("text", "")).strip()]
        if drop_empty
        else list(cues)
    )
    cleaned = [normalize_cue(cue) for cue in selected]
    cleaned.sort(key=lambda cue: (cue["start"], cue["end"]))
    seen: set[str] = set()
    for cue in cleaned:
        if cue["id"] in seen:
            cue["id"] = f"c{uuid.uuid4().hex[:9]}"
        seen.add(cue["id"])
    return cleaned[:MAX_CUES]


def text_chunks(text: str, max_line: int = 42) -> list[str]:
    """Wrap a transcript segment into at most two lines per subtitle cue."""
    import textwrap

    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    if len(text) <= max_line:
        return [text]
    lines = textwrap.wrap(
        text,
        width=max_line,
        break_long_words=False,
        break_on_hyphens=False,
    )
    chunks = ["\n".join(lines[index : index + 2]).strip() for index in range(0, len(lines), 2)]
    if (
        len(chunks) > 1
        and "\n" not in chunks[-1]
        and "\n" not in chunks[-2]
        and len(chunks[-1]) < 18
    ):
        chunks[-2] = f"{chunks[-2]} {chunks[-1]}"
        chunks.pop()
    return [chunk for chunk in chunks if chunk]


def merge_segments(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Join whisper fragments that were split mid-sentence but fit on two lines."""
    merged: list[dict[str, Any]] = []
    for segment in segments:
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        start = float(segment.get("start") or 0.0)
        end = float(segment.get("end") or start)
        if merged:
            previous = merged[-1]
            gap = start - float(previous["end"])
            combined_length = len(previous["text"]) + 1 + len(text)
            if gap <= 0.3 and combined_length <= 84:
                previous["text"] = f"{previous['text']} {text}"
                previous["end"] = end
                previous["words"].extend(segment.get("words") or [])
                continue
        merged.append({"start": start, "end": end, "text": text, "words": list(segment.get("words") or [])})
    return merged


def build_cues(segments: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    for segment in merge_segments(segments):
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        start = max(0.0, float(segment.get("start") or 0.0))
        end = max(start + 0.4, float(segment.get("end") or start + 2.0))
        if duration > 0:
            end = min(end, duration)
        if end <= start:
            continue
        chunks = text_chunks(text)
        if not chunks:
            continue
        segment_words = segment.get("words") or []
        word_tokens = [item for item in re.findall(r"\S+", text)]
        aligned_words = len(segment_words) == len(word_tokens)
        weights = [max(1, len(chunk.replace("\n", " "))) for chunk in chunks]
        total_weight = sum(weights)
        cursor = start
        word_cursor = 0
        for i, chunk in enumerate(chunks):
            if i == len(chunks) - 1:
                chunk_end = end
            else:
                chunk_end = cursor + (end - start) * (weights[i] / total_weight)
            if chunk_end <= cursor + 0.15:
                chunk_end = min(end, cursor + 0.4)
            cue = {
                "id": f"c{uuid.uuid4().hex[:9]}",
                "start": round(cursor, 3),
                "end": round(max(cursor + 0.4, chunk_end), 3),
                "text": chunk,
            }
            chunk_word_count = len(re.findall(r"\S+", chunk))
            if aligned_words:
                cue_words = segment_words[word_cursor : word_cursor + chunk_word_count]
                if len(cue_words) == chunk_word_count:
                    cue["words"] = [
                        {"text": token, "start": float(item["start"]), "end": float(item["end"])}
                        for token, item in zip(re.findall(r"\S+", chunk), cue_words)
                    ]
                    cue["start"] = round(max(0.0, float(cue_words[0]["start"])), 3)
                    cue["end"] = round(max(cue["start"] + 0.2, float(cue_words[-1]["end"])), 3)
                word_cursor += chunk_word_count
            cues.append(cue)
            cursor = chunk_end
    return sort_and_clean_cues(cues)


# ---------------------------------------------------------------------------
# Subtitle formats
# ---------------------------------------------------------------------------


def srt_time(value: float) -> str:
    total_millis = int(round(max(0.0, float(value)) * 1000))
    hours, rem = divmod(total_millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def ass_time(value: float) -> str:
    total_centis = int(round(max(0.0, float(value)) * 100))
    hours, rem = divmod(total_centis, 360_000)
    minutes, rem = divmod(rem, 6000)
    seconds, centis = divmod(rem, 100)
    return f"{hours:01d}:{minutes:02d}:{seconds:02d}.{centis:02d}"


def srt_text(cues: list[dict[str, Any]]) -> str:
    blocks = []
    for index, cue in enumerate(cues, start=1):
        blocks.append(
            f"{index}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['text'].strip()}\n"
        )
    return "\n".join(blocks)


def parse_timestamp(raw: str) -> float | None:
    raw = raw.strip().replace(",", ".")
    match = re.match(r"^(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})(?:\.(\d{1,3}))?$", raw)
    if not match:
        return None
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    millis = int((match.group(4) or "0").ljust(3, "0")[:3])
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def parse_subtitles(content: str) -> list[dict[str, Any]]:
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    content = re.sub(r"^WEBVTT[^\n]*\n", "", content, flags=re.I)
    pattern = re.compile(
        r"(?:^|\n)(?:[^\n]+\n)?"
        r"(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}|\d{1,2}:\d{2}[,.]\d{1,3})"
        r"\s*-->\s*"
        r"(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}|\d{1,2}:\d{2}[,.]\d{1,3})[^\n]*\n"
        r"(.*?)(?=\n\s*\n|\n\d+\s*\n|\Z)",
        re.S,
    )
    cues: list[dict[str, Any]] = []
    for match in pattern.finditer(content):
        start = parse_timestamp(match.group(1))
        end = parse_timestamp(match.group(2))
        if start is None or end is None:
            continue
        body = re.sub(r"<[^>]+>", "", match.group(3)).strip()
        if not body:
            continue
        cues.append(
            {
                "id": f"c{uuid.uuid4().hex[:9]}",
                "start": round(start, 3),
                "end": round(max(start + 0.3, end), 3),
                "text": body,
            }
        )
    return sort_and_clean_cues(cues)[:MAX_CUES]


def ass_color(hex_color: str, opacity: float = 100.0) -> str:
    value = hex_color.lstrip("#")
    try:
        red, green, blue = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError):
        red = green = blue = 255
    alpha = int(round((100 - max(0.0, min(100.0, opacity))) / 100 * 255))
    return f"&H{alpha:02X}{blue:02X}{green:02X}{red:02X}"


def ass_escape(text: str) -> str:
    text = text.replace("\r", "").replace("\\", "\\\\")
    text = text.replace("{", "(").replace("}", ")")
    lines = [line.rstrip() for line in text.split("\n")]
    return r"\N".join(lines)


def cue_word_timings(cue: dict[str, Any]) -> list[dict[str, Any]]:
    tokens = re.findall(r"\S+", str(cue.get("text") or ""))
    if not tokens:
        return []
    start = float(cue.get("start") or 0.0)
    end = max(start + 0.01, float(cue.get("end") or start + 1.0))
    raw_words = cue.get("words") or []
    if len(raw_words) == len(tokens):
        result = []
        for token, raw in zip(tokens, raw_words):
            try:
                word_start = max(start, min(end, float(raw["start"])))
                word_end = max(word_start, min(end, float(raw["end"])))
            except (KeyError, TypeError, ValueError):
                result = []
                break
            result.append({"text": token, "start": word_start, "end": word_end})
        if len(result) == len(tokens) and all(item["end"] > item["start"] for item in result):
            return result
    weights = [max(1, len(token)) for token in tokens]
    duration = end - start
    total = sum(weights)
    cursor = start
    result = []
    for index, (token, weight) in enumerate(zip(tokens, weights)):
        word_end = end if index == len(tokens) - 1 else cursor + duration * weight / total
        result.append({"text": token, "start": cursor, "end": max(cursor + 0.01, word_end)})
        cursor = word_end
    return result


GLOW_TAGS = r"\1a&HFF&\blur"


# Marqueurs de mise en valeur saisis dans le texte du sous-titre :
#   *mot*   -> couleur d'accent        **mot** -> agrandi
#   _mot_   -> serif italique d'accent
EMPHASIS_MARKERS = (("**", "big"), ("*", "accent"), ("_", "script"))
CLOSING_MARKER_RE = re.compile(r"(\*\*|\*|_)([^\w]*)$", re.UNICODE)


def split_emphasis_markers(token: str) -> tuple[str, str, str]:
    opened = ""
    for marker, name in EMPHASIS_MARKERS:
        if token.startswith(marker) and len(token) > len(marker):
            opened = name
            token = token[len(marker) :]
            break
    closed = ""
    match = CLOSING_MARKER_RE.search(token)
    if match:
        for marker, name in EMPHASIS_MARKERS:
            if match.group(1) == marker:
                closed = name
                break
        if closed:
            token = token[: match.start()] + match.group(2)
    return opened, token, closed


def parse_caption_tokens(text: str) -> list[dict[str, str]]:
    """Découpe le texte en mots en gardant la mise en valeur de chacun."""
    active = ""
    tokens = []
    for raw in re.findall(r"\S+", text):
        opened, word, closed = split_emphasis_markers(raw)
        kind = opened or active
        if opened and not closed:
            active = opened
        elif closed:
            active = ""
        tokens.append({"text": word, "kind": kind})
    return tokens


def strip_emphasis(text: str) -> str:
    return " ".join(token["text"] for token in parse_caption_tokens(text)) if text else text


def emphasis_tags(kind: str, style: dict[str, Any]) -> str:
    """Tags ASS pour un mot mis en valeur : couleur, taille ou serif italique."""
    if kind == "accent":
        return r"\1c" + ass_color(style["emphasis_color"])
    if kind == "big":
        scale = int(style.get("emphasis_scale") or 128)
        return r"\fscx" + str(scale) + r"\fscy" + str(scale)
    if kind == "script":
        return r"\fn" + str(style["script_font"]) + r"\1c" + ass_color(style["emphasis_color"])
    return ""


def emphasis_reset(style: dict[str, Any]) -> str:
    """Remet la ligne dans le style de base après un mot mis en valeur."""
    return r"\1c" + ass_color(style["color"]) + r"\fscx100\fscy100\fn" + str(style["font"])


def word_animation_tags(animation: str) -> str:
    """Tags ASS appliqués au mot actif, calqués sur les animations AutoSubtitles."""
    if animation == "pop":
        return r"\fscx74\fscy74\t(0,130,\fscx100\fscy100)"
    if animation == "bounce":
        return r"\fscx112\fscy86\t(0,110,\fscx94\fscy106)\t(110,240,\fscx100\fscy100)"
    if animation == "shake":
        return r"\frz354\t(0,80,\frz6)\t(80,170,\frz0)"
    return ""


def ass_karaoke_events(
    cue: dict[str, Any],
    style: dict[str, Any],
    event_prefix: str = "",
    width: int = 1920,
    height: int = 1080,
    font_size: int = 82,
) -> list[str]:
    """Découpe un sous-titre en groupes de mots, avec surbrillance du mot dit.

    La boîte de surbrillance n'est pas calculée ici : elle est dessinée par
    libass (BorderStyle=3) sur une ligne jumelle du texte, invisible sauf
    derrière le mot actif. Les deux lignes partagent police, taille, marges et
    animation : la boîte tombe donc toujours exactement sur le bon mot.
    """
    text = str(cue.get("text") or "").strip()
    parsed = parse_caption_tokens(text)
    if style["uppercase"]:
        for item in parsed:
            item["text"] = item["text"].upper()
    tokens = [item["text"] for item in parsed]
    kinds = [item["kind"] for item in parsed]
    timings = cue_word_timings(cue)
    if len(tokens) != len(timings):
        return []
    max_words = max(1, int(style.get("max_words") or 3))
    glow = float(style.get("glow") or 0)
    mode = str(style.get("highlight_mode") or "box")
    if int(style.get("background") or 0) > 0 and mode == "box":
        # un fond plein occupe déjà la ligne : la surbrillance passe en couleur
        mode = "color"
    start = float(cue["start"])
    end = float(cue["end"])
    boundaries = sorted(
        {
            start,
            end,
            *(
                max(start, min(end, point))
                for item in timings
                for point in (item["start"], item["end"])
            ),
        }
    )
    active_color = ass_color(style["highlight_color"])
    active_text_color = ass_color(style.get("highlight_text_color") or "#FFFFFF")
    base_color = ass_color(style["color"])
    animation = str(style.get("caption_animation") or "none")
    hide_border = r"\1a&HFF&\3a&HFF&\4a&HFF&"
    box_border = str(style.get("_box_border") or "")
    show_border = r"\3a&H00&"
    events = []

    for interval_start, interval_end in zip(boundaries, boundaries[1:]):
        if interval_end - interval_start < 0.01:
            continue
        midpoint = (interval_start + interval_end) / 2
        active_index = next(
            (index for index, item in enumerate(timings) if item["start"] <= midpoint < item["end"]),
            None,
        )
        visible_end = active_index + 1 if active_index is not None else max(
            (index + 1 for index, item in enumerate(timings) if item["end"] <= midpoint),
            default=0,
        )
        visible_start = max(0, visible_end - max_words)
        if visible_end <= visible_start:
            continue
        highlighted = (
            active_index is not None
            and bool(style.get("word_highlight"))
            and visible_start <= active_index < visible_end
        )
        animation_tags = word_animation_tags(animation) if highlighted else ""

        # ---- ligne de texte ----
        rendered = []
        for index in range(visible_start, visible_end):
            escaped = ass_escape(tokens[index])
            tags = []
            kind = kinds[index]
            if kind:
                tags.append(emphasis_tags(kind, style))
            if highlighted and index == active_index:
                if mode == "box":
                    tags.append(r"\1c" + active_text_color)
                elif mode == "color":
                    tags.append(r"\1c" + active_color)
                if animation_tags:
                    tags.append(animation_tags)
            tag_text = "".join(tag for tag in tags if tag)
            if tag_text:
                reset = emphasis_reset(style) + r"\frz0"
                escaped = "{" + tag_text + "}" + escaped + "{" + reset + "}"
            rendered.append(escaped)
        line_text = " ".join(rendered)
        events.append(
            "Dialogue: 2,"
            f"{ass_time(interval_start)},{ass_time(interval_end)},Default,,0,0,0,,"
            f"{event_prefix}{line_text}"
        )
        if glow > 0:
            events.append(
                "Dialogue: 0,"
                f"{ass_time(interval_start)},{ass_time(interval_end)},Glow,,0,0,0,,"
                f"{{{GLOW_TAGS}{glow:.1f}}}{event_prefix}{line_text}"
            )

        # ---- ligne jumelle qui ne porte que la boîte ----
        if highlighted and mode == "box":
            box_parts = []
            for index in range(visible_start, visible_end):
                escaped = ass_escape(tokens[index])
                # la ligne jumelle doit garder exactement les mêmes métriques :
                # on y rejoue donc la taille et la police des mots mis en valeur
                metrics = emphasis_tags(kinds[index], style) if kinds[index] else ""
                reset = emphasis_reset(style) if metrics else ""
                if index == active_index:
                    box_parts.append(
                        "{" + show_border + box_border + metrics + animation_tags + "}"
                        + escaped
                        + "{" + hide_border + reset + "}"
                    )
                elif metrics:
                    box_parts.append("{" + metrics + "}" + escaped + "{" + reset + "}")
                else:
                    box_parts.append(escaped)
            events.append(
                "Dialogue: 1,"
                f"{ass_time(interval_start)},{ass_time(interval_end)},Highlight,,0,0,0,,"
                f"{{{hide_border}}}{event_prefix}{' '.join(box_parts)}"
            )
    return events


def build_ass(
    cues: list[dict[str, Any]],
    style: dict[str, Any],
    width: int,
    height: int,
) -> str:
    width = max(320, int(width or 1920))
    height = max(180, int(height or 1080))
    scale = height / 1080.0
    font_size = max(12, round(style["size"] * scale * font_size_correction(style["font"])))
    outline = style["outline"] * scale
    shadow = style["shadow"] * scale
    spacing = style["letter_spacing"] * scale
    margin_v = style["margin_v"] * scale
    # largeur du bloc de texte : c'est elle qui décide des retours à la ligne
    margin_side = max(0, round(width * (100 - int(style.get("max_width") or 86)) / 200))
    background = int(style.get("background") or 0)

    if background > 0:
        border_style = 3
        border_width = max(3.0, 7.0 * scale + outline * 0.4)
        outline_color = ass_color(style["bg_color"], background)
    else:
        border_style = 1
        border_width = outline
        outline_color = ass_color(style["outline_color"], 100)

    # Les polices livrées sont déjà très grasses : le faux gras libass
    # décalerait le rendu par rapport aux mesures de l'aperçu.
    bold_flag = "0" if style["font"] in BUNDLED_FONTS else ("-1" if style["bold"] else "0")
    highlight_box_color = ass_color(style.get("highlight_color") or "#ED3D5B")
    css_size = style["size"] * scale
    correction = font_size_correction(style["font"])
    highlight_pad = max(2.0, css_size * 0.10)
    box_height = max(1.17, correction) * css_size
    highlight_pad_y = max(0.0, (box_height - correction * css_size) / 2)
    glow = float(style.get("glow") or 0)
    glow_width = max(1.0, glow * 0.75 * scale)
    # Tout est positionné explicitement au centre de la ligne : c'est le seul
    # moyen que le rendu tombe au même endroit que le calque HTML de l'aperçu,
    # qui place le texte dans une boîte de 1,17 em.
    alignment = 5
    text_color = ass_color(style["color"], 100)
    back_color = "&H96000000" if shadow else "&HFF000000"
    line_box = style["size"] * scale * 1.17
    position = style["position"]
    if position == "free":
        x = round(width * float(style.get("position_x", 50)) / 100)
        y = round(height * float(style.get("position_y", 75)) / 100)
    else:
        x = width // 2
        if position == "bottom":
            y = round(height - margin_v - line_box / 2)
        elif position == "top":
            y = round(margin_v + line_box / 2)
        else:
            y = height // 2
    if style.get("caption_animation") == "slide":
        offset = max(8, round(24 * scale))
        initial_y = y - offset if position == "top" else y + offset
        event_prefix = rf"{{\an5\move({x},{initial_y},{x},{y},0,180)}}"
    else:
        event_prefix = rf"{{\an5\pos({x},{y})}}"
    if style.get("caption_animation") == "fade":
        event_prefix += r"{\fad(100,0)}"

    script = f"""[Script Info]
Title: Cadence subtitles
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style['font']},{font_size},{text_color},&H000000FF,{outline_color},{back_color},{bold_flag},{'-1' if style['italic'] else '0'},0,0,100,100,{spacing:.1f},0,{border_style},{border_width:.1f},{shadow:.1f},{alignment},{margin_side},{margin_side},0,1
Style: Glow,{style['font']},{font_size},{text_color},&H000000FF,{text_color},&H00000000,{bold_flag},{'-1' if style['italic'] else '0'},0,0,100,100,{spacing:.1f},0,1,{glow_width:.1f},0,{alignment},{margin_side},{margin_side},0,1
Style: Highlight,{style['font']},{font_size},{text_color},&H000000FF,{highlight_box_color},&H00000000,{bold_flag},{'-1' if style['italic'] else '0'},0,0,100,100,{spacing:.1f},0,3,{highlight_pad:.1f},0,{alignment},{margin_side},{margin_side},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # la boîte reprend exactement la géométrie du calque HTML
    style = {**style, "_box_border": rf"\xbord{highlight_pad:.1f}\ybord{highlight_pad_y:.1f}"}
    events = []
    for cue in cues:
        text = cue["text"].strip()
        if not text:
            continue
        parsed = parse_caption_tokens(text)
        if style["uppercase"]:
            for item in parsed:
                item["text"] = item["text"].upper()
        pieces = []
        for item in parsed:
            piece = ass_escape(item["text"])
            if item["kind"]:
                piece = (
                    "{" + emphasis_tags(item["kind"], style) + "}"
                    + piece
                    + "{" + emphasis_reset(style) + "}"
                )
            pieces.append(piece)
        text = " ".join(pieces)
        highlighted_events = ass_karaoke_events(cue, style, event_prefix, width, height, font_size)
        if highlighted_events:
            events.extend(highlighted_events)
            continue
        if glow > 0:
            events.append(
                "Dialogue: 0,"
                f"{ass_time(cue['start'])},{ass_time(cue['end'])},Glow,,0,0,0,,"
                f"{{{GLOW_TAGS}{glow:.1f}}}{event_prefix}{text}"
            )
        events.append(
            "Dialogue: 2,"
            f"{ass_time(cue['start'])},{ass_time(cue['end'])},Default,,0,0,0,,"
            f"{event_prefix}{text}"
        )
    if not events:
        events.append("Dialogue: 0,0:00:00.00,0:00:00.10,Default,,0,0,0,, ")
    return script + "\n".join(events) + "\n"


def effect_filter(effect: str) -> str:
    return {
        "none": "",
        "bw": "hue=s=0,eq=contrast=1.06:brightness=-0.01",
        "sepia": "colorbalance=rs=.30:gs=.12:bs=-.10:rm=.18:gm=.06:bm=-.06,eq=saturation=0.82:contrast=1.03",
        "cinema": "eq=contrast=1.13:saturation=1.14:brightness=-0.02,colorbalance=bs=.05",
        "cool": "colorbalance=bs=.14:gs=.02:rs=-.05,eq=saturation=1.06:contrast=1.02",
        "warm": "colorbalance=rs=.13:bs=-.08,eq=saturation=1.10:contrast=1.04:brightness=0.01",
    }.get(effect, "")


# ---------------------------------------------------------------------------
# Whisper / jobs
# ---------------------------------------------------------------------------

JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()
MODEL_CACHE: dict[str, Any] = {}
MODEL_CACHE_LOCK = threading.Lock()
TRANSCRIBE_LOCK = threading.Lock()
EXPORT_LOCK = threading.Lock()


def create_job(kind: str, project_id: str) -> dict[str, Any]:
    job = {
        "id": uuid.uuid4().hex,
        "type": kind,
        "project_id": project_id,
        "status": "queued",
        "progress": 0,
        "message": "En attente…",
        "created_at": utc_now(),
        "result": None,
        "error": None,
    }
    with JOBS_LOCK:
        JOBS[job["id"]] = job
    return job


def update_job(job_id: str, **changes: Any) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            return
        job.update(changes)
        if "progress" in changes:
            job["progress"] = round(float(changes["progress"]), 1)


def public_job(job: dict[str, Any]) -> dict[str, Any]:
    with JOBS_LOCK:
        return {
            "id": job["id"],
            "type": job["type"],
            "project_id": job["project_id"],
            "status": job["status"],
            "progress": job["progress"],
            "message": job["message"],
            "error": job["error"],
            "result": job["result"],
        }


def whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401

        return True
    except Exception:
        return False


def find_model_path(name: str) -> Path | None:
    if name not in MODELS:
        return None
    env_dir = os.environ.get("CADENCE_MODEL_DIR")
    roots = []
    if env_dir:
        roots.extend([Path(env_dir) / f"faster-whisper-{name}", Path(env_dir) / name])
    roots.extend(
        [
            BASE_DIR / "models" / f"faster-whisper-{name}",
            BASE_DIR / "models" / name,
        ]
    )
    for root in roots:
        if (root / "model.bin").exists():
            return root

    repo = MODELS[name]["repo"].replace("/", "--")
    hub = Path.home() / ".cache" / "huggingface" / "hub" / f"models--{repo}"
    snapshots = hub / "snapshots"
    if snapshots.exists():
        found = sorted(
            (item for item in snapshots.iterdir() if (item / "model.bin").exists()),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        if found:
            return found[0]
    return None


def model_status() -> dict[str, Any]:
    status = {}
    for name, meta in MODELS.items():
        path = find_model_path(name)
        status[name] = {
            "label": meta["label"],
            "description": meta["description"],
            "available": path is not None,
            "cached": path is not None,
        }
    return status


def get_whisper_model(name: str, job_id: str) -> Any:
    from faster_whisper import WhisperModel

    path = find_model_path(name)
    key = str(path) if path else name
    with MODEL_CACHE_LOCK:
        cached = MODEL_CACHE.get(key)
        if cached is not None:
            return cached
        # Seul le libellé change : la progression est pilotée par l'appelant,
        # qui peut la ramener sur une portion de barre (détection de clips).
        update_job(job_id, message="Chargement du moteur de transcription…")
        model = WhisperModel(
            str(path) if path else name,
            device="cpu",
            compute_type="int8",
            cpu_threads=max(2, min(8, (os.cpu_count() or 4))),
        )
        # A single model in memory keeps RAM usage predictable.
        MODEL_CACHE.clear()
        MODEL_CACHE[key] = model
        return model


def friendly_transcription_error(error: Exception) -> str:
    message = str(error)
    lowered = message.lower()
    if "connection" in lowered or "huggingface" in lowered or "download" in lowered:
        return (
            "Le modèle de transcription n'a pas pu être chargé. "
            "Vérifiez votre connexion, ou importez directement un fichier SRT."
        )
    if "cublas" in lowered or "cuda" in lowered:
        return "Le moteur audio a rencontré un problème matériel. Relancez Cadence et réessayez."
    if "ffmpeg" in lowered:
        return "FFmpeg n'a pas pu préparer l'audio de cette vidéo."
    return f"La transcription a échoué : {message}"


def run_transcription(
    job_id: str,
    project_id: str,
    language: str,
    model_name: str,
    floor: float = 3.0,
    ceiling: float = 100.0,
) -> dict[str, Any]:
    """Transcrit la vidéo, enregistre les sous-titres, et rend un résumé.

    La progression est ramenée dans l'intervalle `[floor, ceiling]` : la
    détection de clips enchaîne sur la même barre sans que l'avancement reparte
    en arrière. Les erreurs remontent à l'appelant, qui décide du message.
    """

    def step(ratio: float, message: str) -> None:
        bounded = max(0.0, min(1.0, ratio))
        update_job(job_id, progress=floor + (ceiling - floor) * bounded, message=message)

    step(0.0, "Préparation de l'audio…")
    with TRANSCRIBE_LOCK:
        project = load_project(project_id)
        folder = PROJECTS_DIR / project_id
        if not project.get("has_audio"):
            raise RuntimeError("Cette vidéo ne contient aucune piste audio.")
        audio = ensure_audio(project, folder)
        step(0.04, "Extraction de la parole…")

        model = get_whisper_model(model_name, job_id)
        step(0.1, "Écoute de la vidéo…")

        segments_iter, info = model.transcribe(
            str(audio),
            language=None if language == "auto" else language,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 320},
            condition_on_previous_text=False,
            word_timestamps=True,
        )

        duration = float(project.get("duration") or getattr(info, "duration", 0) or 0)
        raw_segments: list[dict[str, Any]] = []
        for segment in segments_iter:
            text = segment.text.strip()
            if text:
                words = []
                for word in getattr(segment, "words", None) or []:
                    word_text = str(getattr(word, "word", "") or "").strip()
                    try:
                        word_start = float(word.start)
                        word_end = float(word.end)
                    except (AttributeError, TypeError, ValueError):
                        continue
                    if word_text and word_end > word_start:
                        words.append({"text": word_text, "start": word_start, "end": word_end})
                raw_segments.append(
                    {
                        "start": float(segment.start),
                        "end": float(segment.end),
                        "text": text,
                        "words": words,
                    }
                )
            if duration > 0:
                ratio = 0.12 + 0.82 * min(1.0, float(segment.end) / duration)
                step(ratio, f"Transcription en cours · {int(ratio * 100)} %")

        if not raw_segments:
            raise RuntimeError(
                "Aucune parole n'a été détectée. Essayez un autre modèle ou vérifiez le volume de la vidéo."
            )

        step(0.97, "Mise en forme des sous-titres…")
        cues = build_cues(raw_segments, duration)
        if not cues:
            raise RuntimeError("Les sous-titres n'ont pas pu être générés.")

        project["cues"] = cues
        project["detected_language"] = getattr(info, "language", None)
        project["language_probability"] = round(
            float(getattr(info, "language_probability", 0) or 0), 3
        )
        save_project(project)
        gc.collect()
        return {
            "cue_count": len(cues),
            "language": project["detected_language"],
            "language_probability": project["language_probability"],
            "cues": cues,
        }


def transcribe_worker(
    job_id: str, project_id: str, language: str, model_name: str
) -> None:
    try:
        update_job(job_id, status="running", progress=3, message="Préparation de l'audio…")
        summary = run_transcription(job_id, project_id, language, model_name)
        update_job(
            job_id,
            status="done",
            progress=100,
            message=f"{summary['cue_count']} sous-titres générés",
            result=summary,
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Transcription failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="La transcription a échoué",
            error=friendly_transcription_error(error),
        )


# ---------------------------------------------------------------------------
# Video rendering
# ---------------------------------------------------------------------------


def safe_export_name(project: dict[str, Any], suffix: str = "") -> str:
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(project.get("original_name") or "video").stem)
    stem = stem.strip("-_")[:38] or "video"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if suffix:
        return f"cadence-{stem}-{stamp}-{suffix}.mp4"
    return f"cadence-{stem}-{stamp}.mp4"


def quality_settings(name: str) -> dict[str, Any]:
    return QUALITIES.get(name, QUALITIES["balanced"])


def run_render(
    job_id: str,
    project_id: str,
    floor: float = 2.0,
    ceiling: float = 100.0,
) -> dict[str, Any]:
    """Incruste les sous-titres et encode le MP4 final. Rend le descriptif.

    Comme `run_transcription`, la progression est ramenée dans `[floor, ceiling]`
    pour qu'un export en série — les clips qu'on envoie à YouTube Automate —
    avance d'un seul mouvement sur une seule barre.
    """

    def step(ratio: float, message: str) -> None:
        bounded = max(0.0, min(1.0, ratio))
        update_job(job_id, progress=floor + (ceiling - floor) * bounded, message=message)

    with EXPORT_LOCK:
            step(0.0, "Préparation du rendu…")
            project = load_project(project_id)
            folder = PROJECTS_DIR / project_id
            source = folder / project["source_file"]
            exports = folder / "exports"
            exports.mkdir(parents=True, exist_ok=True)

            ass_path = folder / "subtitles.ass"
            ass_path.write_text(
                build_ass(
                    project["cues"],
                    project["style"],
                    int(project.get("width") or 1920),
                    int(project.get("height") or 1080),
                ),
                encoding="utf-8",
            )

            quality = quality_settings(project.get("quality", "balanced"))
            effect = effect_filter(project.get("effect", "none"))
            filters = []
            if effect:
                filters.append(effect)
            if project["cues"]:
                # Les polices livrées sont copiees dans le projet : FFmpeg les lit
                # via un chemin relatif, sans souci d'echappement Windows.
                fonts_target = folder / "fonts"
                fonts_target.mkdir(exist_ok=True)
                wanted = BUNDLED_FONTS.get(project["style"].get("font"))
                if wanted:
                    source_font = FONTS_DIR / wanted
                    if source_font.exists():
                        shutil.copy2(source_font, fonts_target / wanted)
                filters.append("ass=subtitles.ass:fontsdir=fonts")
            elif effect:
                filters.append("null")

            target_name = safe_export_name(project, job_id[:4])
            temp_name = f".rendering-{job_id}.mp4"
            target = exports / target_name
            temp_target = exports / temp_name
            command = [
                FFMPEG,
                "-hide_banner",
                "-nostdin",
                "-loglevel",
                "error",
                "-y",
                "-i",
                project["source_file"],
                "-map",
                "0:v:0",
            ]
            if project.get("has_audio"):
                command += ["-map", "0:a?"]
            if filters:
                command += ["-vf", ",".join(filters)]

            # La définition, la cadence et le rapport d'image du fichier source
            # sont conservés : aucun filtre de redimensionnement n'est appliqué.
            source_pix_fmt = str(project.get("pix_fmt") or "")
            if "10" in source_pix_fmt or "p010" in source_pix_fmt:
                pix_fmt = "yuv420p10le"
                profile = ["-profile:v", "high10"]
            else:
                pix_fmt = "yuv420p"
                profile = []
            if pix_fmt == "yuv420p10le":
                # Le 10 bits reste sur le processeur : les encodeurs matériels
                # grand public ne gèrent pas le profil high10 en H.264.
                command += [
                    "-c:v", "libx264",
                    "-preset", quality["preset"],
                    "-crf", str(quality["crf"]),
                    "-pix_fmt", pix_fmt,
                    *profile,
                ]
            else:
                command += encoder.args(
                    project.get("quality", "balanced"), crf=quality["crf"]
                )
            command += ["-movflags", "+faststart"]
            # On réinscrit la colorimétrie d'origine pour que les couleurs ne
            # dérivent pas à la lecture.
            for flag, key in (
                ("-colorspace", "color_space"),
                ("-color_primaries", "color_primaries"),
                ("-color_trc", "color_transfer"),
            ):
                value = str(project.get(key) or "")
                if value and value not in {"unknown", "reserved"}:
                    command += [flag, value]
            if project.get("has_audio"):
                if str(project.get("audio_codec") or "") in AUDIO_PASSTHROUGH:
                    command += ["-c:a", "copy"]
                else:
                    command += ["-c:a", "aac", "-b:a", "256k"]
            else:
                command += ["-an"]
            command += [
                "-sn",
                "-dn",
                "-progress",
                "pipe:1",
                "-stats_period",
                "0.4",
                str(temp_target),
            ]

            process = subprocess.Popen(
                command,
                cwd=str(folder),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            duration = float(project.get("duration") or 0)
            last_update = 0.0
            assert process.stdout is not None
            for line in process.stdout:
                line = line.strip()
                if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                    try:
                        seconds = int(line.split("=", 1)[1]) / 1_000_000
                    except (ValueError, IndexError):
                        continue
                    now = time.time()
                    if now - last_update > 0.35:
                        ratio = 0.04 + min(0.94, seconds / duration * 0.94) if duration > 0 else 0.5
                        message = "Encodage de la vidéo…" if seconds > 1 else "Incrustation des sous-titres…"
                        step(ratio, message)
                        last_update = now
            returncode = process.wait()
            if returncode != 0:
                temp_target.unlink(missing_ok=True)
                raise RuntimeError("FFmpeg n'a pas pu encoder la vidéo finale.")
            if not temp_target.exists() or temp_target.stat().st_size == 0:
                raise RuntimeError("Le fichier exporté est vide.")
            temp_target.replace(target)
            project.setdefault("exports", [])
            project["exports"] = [
                {
                    "filename": target_name,
                    "created_at": utc_now(),
                    "size": target.stat().st_size,
                }
            ] + project["exports"][:19]
            save_project(project)
            return {
                "filename": target_name,
                "size": target.stat().st_size,
                "path": str(target),
                "download_url": f"/api/projects/{project_id}/exports/{target_name}",
                "effect": project.get("effect", "none"),
                "quality": project.get("quality", "balanced"),
                "cue_count": len(project["cues"]),
            }


def render_worker(job_id: str, project_id: str) -> None:
    try:
        update_job(job_id, status="running", progress=2, message="Préparation du rendu…")
        result = run_render(job_id, project_id)
        update_job(
            job_id,
            status="done",
            progress=100,
            message="Vidéo prête à télécharger",
            result=result,
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Render failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="L'export a échoué",
            error=f"Impossible d'exporter la vidéo : {error}",
        )


# ---------------------------------------------------------------------------
# Clips viraux : ingestion par lien, détection, découpe, programmation
# ---------------------------------------------------------------------------

CLIP_LOCK = threading.Lock()

# Avancement du téléchargement de l'image, par projet. Protégé par JOBS_LOCK,
# comme les jobs : ce sont les mêmes lecteurs.
VIDEO_FETCH: dict[str, dict[str, Any]] = {}


def video_fetch_state(project: dict[str, Any]) -> dict[str, Any]:
    """État de l'image d'un projet : présente, en cours, ou en échec."""
    folder = PROJECTS_DIR / project["id"]
    if (folder / (project.get("source_file") or "source.mp4")).exists():
        return {"state": "ready", "progress": 100, "message": "Image prête"}
    with JOBS_LOCK:
        live = VIDEO_FETCH.get(project["id"])
    if live:
        return dict(live)
    declared = project.get("video_state") or "ready"
    if declared == "error":
        return {"state": "error", "progress": 100, "message": project.get("video_error") or "Image absente"}
    return {"state": declared, "progress": 0, "message": "Récupération de l'image…"}


def wait_for_video(project_id: str, on_progress, timeout: float = 900.0) -> Path:
    """Attend que l'image soit là, en relayant l'avancement.

    La découpe est la première étape qui a besoin de l'image. Si elle arrive
    avant la fin du téléchargement — ce qui est fréquent quand les sous-titres
    étaient déjà publiés — on patiente ici plutôt que d'échouer.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        project = load_project(project_id)
        state = video_fetch_state(project)
        if state["state"] == "ready":
            return PROJECTS_DIR / project_id / (project.get("source_file") or "source.mp4")
        if state["state"] == "error":
            raise RuntimeError(state["message"])
        on_progress(state)
        time.sleep(1.0)
    raise RuntimeError("La récupération de l'image a pris trop de temps.")

# Géométrie des sous-titres sur un clip vertical. `build_ass` exprime les
# tailles dans un repère de 1080 pixels de haut puis les met à l'échelle : sur
# une image de 1920 de haut et 1080 de large, la taille 86 du style paysage
# donnerait des mots deux fois trop gros. On repart donc d'une taille pensée
# pour le 9:16, et on remonte le bloc de texte au-dessus de l'interface YouTube.
# Géométrie et police des sous-titres d'un clip vertical.
#
# `build_ass` exprime les tailles dans un repère de 1080 pixels de haut puis les
# met à l'échelle : sur une image de 1920 de haut et 1080 de large, le réglage
# du format paysage donnerait des mots deux fois trop gros. On repart donc d'une
# taille pensée pour le 9:16, et on remonte le bloc de texte à 28 % du bas, au
# -dessus de l'interface de YouTube.
#
# Bebas Neue est une condensée à capitales : elle tient beaucoup plus de mots
# par ligne que Lilita One, d'où une taille un peu plus généreuse et un bloc de
# texte un peu plus large.
VERTICAL_STYLE_OVERRIDES = {
    "font": "Cadence Bebas Neue",
    "size": 68,
    "margin_v": 300,
    "max_width": 84,
    "uppercase": True,
    "position": "bottom",
}

CLIP_PRESETS = [
    {"id": key, "label": viral.PRESET_LABELS[key], "min": bounds[0], "max": bounds[1]}
    for key, bounds in viral.PRESETS.items()
]


def clip_style(parent_style: dict[str, Any]) -> dict[str, Any]:
    """Style du clip : l'allure du parent, la géométrie du format vertical."""
    return sanitize_style({**parent_style, **VERTICAL_STYLE_OVERRIDES})


def serialize_clip_project(project: dict[str, Any]) -> dict[str, Any]:
    """Vue courte d'un clip, pour la grille de l'atelier."""
    data = serialize_project(project, full=False)
    meta = project.get("clip_meta") or {}
    data["clip_meta"] = meta
    data["parent_id"] = project.get("parent_id")
    exports = project.get("exports") or []
    data["exported"] = bool(exports)
    # Le lecteur de l'atelier montre l'export fini s'il existe, le clip recadré
    # sinon : dans les deux cas l'utilisateur voit ce qu'il a produit.
    data["last_export"] = (
        f"/api/projects/{project['id']}/exports/{exports[0]['filename']}" if exports else ""
    )
    # L'éditeur ouvre un projet par `?p=<id>` : même paramètre que son routeur.
    data["editor_url"] = f"/?p={project['id']}"
    return data


def video_worker(project_id: str, url: str) -> None:
    """Récupère l'image en tâche de fond, pendant que l'analyse tourne.

    L'analyse n'a besoin que du son. L'image, elle, ne sert qu'à la découpe —
    qui vient plus tard, après que l'utilisateur a trié les passages. On la
    télécharge donc en parallèle, sans faire attendre personne.
    """
    folder = PROJECTS_DIR / project_id
    try:
        def on_progress(ratio: float, message: str) -> None:
            with JOBS_LOCK:
                VIDEO_FETCH[project_id] = {
                    "state": "downloading",
                    "progress": round(ratio * 100, 1),
                    "message": message,
                }

        info = pipeline.download(url, folder, on_progress)
        source = folder / info["source_file"]
        media = probe_media(source)

        # Le fil de l'image démarre avant celui du son : il se peut que le
        # projet ne soit pas encore écrit quand l'image arrive la première.
        for _ in range(60):
            if (folder / "project.json").exists():
                break
            time.sleep(0.5)
        project = load_project(project_id)
        project.update(media)
        project["source_file"] = info["source_file"]
        project["video_state"] = "ready"
        # La vignette de la plateforme laisse place à une vraie image du film.
        make_thumbnail(source, folder / "thumbnail.jpg", media["duration"])
        save_project(project)
        with JOBS_LOCK:
            VIDEO_FETCH[project_id] = {"state": "ready", "progress": 100, "message": "Image prête"}
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Background video fetch failed")
        with JOBS_LOCK:
            VIDEO_FETCH[project_id] = {
                "state": "error",
                "progress": 100,
                "message": str(error),
            }
        try:
            project = load_project(project_id)
            project["video_state"] = "error"
            project["video_error"] = str(error)
            save_project(project)
        except Exception:
            pass


def ingest_worker(job_id: str, project_id: str, url: str, language: str = "auto") -> None:
    """Prépare un projet à partir d'un lien, le plus vite possible.

    L'ordre compte : on récupère d'abord le **son** et les **sous-titres déjà
    publiés** avec la vidéo, ce qui suffit à lancer l'analyse. L'image part en
    tâche de fond. Une vidéo de six minutes est analysable en une quinzaine de
    secondes au lieu de trois minutes.
    """
    folder = PROJECTS_DIR / project_id
    try:
        update_job(job_id, status="running", progress=2, message="Lecture du lien…")
        folder.mkdir(parents=True, exist_ok=True)

        # Les deux téléchargements partent ensemble. Le son pèse dix fois moins
        # et arrive largement le premier ; l'image profite de tout le temps de
        # l'analyse au lieu de ne commencer qu'après.
        with JOBS_LOCK:
            VIDEO_FETCH[project_id] = {
                "state": "downloading",
                "progress": 0,
                "message": "Récupération de l'image…",
            }
        threading.Thread(
            target=video_worker,
            args=(project_id, url),
            daemon=True,
            name=f"video-{project_id}",
        ).start()

        def on_progress(ratio: float, message: str) -> None:
            update_job(job_id, progress=2 + ratio * 60, message=message)

        grabbed = pipeline.download_audio(url, folder, on_progress)
        update_job(job_id, progress=66, message="Préparation du son…")

        # L'audio est converti une fois pour toutes au format qu'attendent
        # Whisper et le calcul de l'enveloppe d'énergie.
        audio_source = folder / grabbed["audio_file"]
        result = ffmpeg(
            ["-i", str(audio_source), "-vn", "-ac", "1", "-ar", "16000",
             "-c:a", "pcm_s16le", str(folder / "audio.wav")]
        )
        if result.returncode != 0:
            raise RuntimeError("La bande son n'a pas pu être préparée.")

        update_job(job_id, progress=76, message="Recherche des sous-titres publiés…")
        captions = pipeline.fetch_captions(grabbed["info"], language)

        update_job(job_id, progress=86, message="Vignette…")
        pipeline.download_thumbnail(grabbed["thumbnail"], folder / "thumbnail.jpg")
        make_waveform(folder / "audio.wav", folder / "waveform.png", True)

        duration = grabbed["duration"]
        project = {
            "id": project_id,
            "kind": "source",
            "name": (grabbed["title"] or "Vidéo importée")[:80],
            "original_name": f"{grabbed['title'][:60] or 'video'}.mp4",
            "source_file": "source.mp4",
            "source_url": grabbed["webpage_url"],
            "source_site": grabbed["extractor"],
            "source_author": grabbed["uploader"],
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "detected_language": None,
            "language_probability": None,
            "cues": [],
            "style": dict(DEFAULT_STYLE),
            "effect": "none",
            "quality": "balanced",
            "clips": [],
            # L'image n'est pas encore là : la découpe l'attendra si besoin.
            "video_state": "downloading",
            "duration": round(duration, 3),
            "width": grabbed["width"] or 1920,
            "height": grabbed["height"] or 1080,
            "fps": grabbed["fps"] or 30.0,
            "has_audio": True,
            "size": 0,
            "pix_fmt": "",
            "video_codec": "",
            "audio_codec": "aac",
            "color_space": "",
            "color_primaries": "",
            "color_transfer": "",
            "rotation": 0,
        }

        caption_note = ""
        if captions:
            cues = build_cues(captions["segments"], duration)
            if cues:
                project["cues"] = cues
                project["detected_language"] = captions["language"]
                project["language_probability"] = 1.0
                kind = "automatiques" if captions["kind"] == "auto" else "officiels"
                caption_note = f"{len(cues)} sous-titres {kind} récupérés"
        save_project(project)

        update_job(
            job_id,
            status="done",
            progress=100,
            message=caption_note or "Son récupéré, prêt à analyser",
            result={
                "project": serialize_project(project),
                "captions": bool(caption_note),
                "caption_note": caption_note,
            },
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        # Le dossier n'est effacé que si rien d'utile n'y est encore arrivé :
        # le fil de l'image écrit peut-être dedans en ce moment même.
        if not (folder / "project.json").exists():
            with JOBS_LOCK:
                VIDEO_FETCH.pop(project_id, None)
            shutil.rmtree(folder, ignore_errors=True)
        app.logger.exception("Ingest failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="Le téléchargement a échoué",
            error=str(error),
        )


def analyze_worker(job_id: str, project_id: str, options: dict[str, Any]) -> None:
    """Transcrit la vidéo si besoin, puis en extrait les meilleurs passages."""
    try:
        update_job(job_id, status="running", progress=2, message="Préparation…")
        project = load_project(project_id)

        # Quand les sous-titres étaient déjà publiés avec la vidéo, ils ont été
        # posés à l'ingestion : il n'y a plus rien à transcrire.
        if not project.get("cues"):
            if not project.get("has_audio"):
                raise RuntimeError(
                    "Cette vidéo n'a pas de piste audio : il n'y a rien à analyser."
                )
            if not whisper_available():
                raise RuntimeError(
                    "Le moteur de transcription n'est pas installé. Consultez le README."
                )
            run_transcription(
                job_id,
                project_id,
                options["language"],
                options["model"],
                floor=3.0,
                ceiling=72.0,
            )
            project = load_project(project_id)

        update_job(job_id, progress=76, message="Recherche des moments forts…")
        folder = PROJECTS_DIR / project_id
        audio: Path | None = folder / "audio.wav"
        if audio is not None and not audio.exists():
            try:
                audio = ensure_audio(project, folder)
            except Exception:
                # L'enveloppe audio n'est qu'un signal d'appoint : la notation
                # se fait sur le texte si elle manque.
                audio = None

        clips = viral.detect_moments(
            project["cues"],
            float(project.get("duration") or 0),
            preset=options["preset"],
            limit=options["limit"],
            wav_path=audio,
            keywords=options["keywords"],
        )
        if not clips:
            raise RuntimeError(
                "Aucun passage assez autonome n'a été trouvé. Essayez un palier de "
                "durée plus court, ou retirez les mots-clés."
            )

        update_job(job_id, progress=96, message="Notation des passages…")
        project["clips"] = clips
        project["clip_preset"] = options["preset"]
        project["clip_keywords"] = options["keywords"]
        project["kind"] = "source"
        save_project(project)

        update_job(
            job_id,
            status="done",
            progress=100,
            message=f"{len(clips)} moments retenus",
            result={
                "clips": clips,
                "detected_language": project.get("detected_language"),
                "cue_count": len(project["cues"]),
            },
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Clip detection failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="L'analyse a échoué",
            error=friendly_transcription_error(error)
            if "transcri" in str(error).lower()
            else str(error),
        )


def refine_worker(job_id: str, project_id: str) -> None:
    """Renote les passages et réécrit leurs métadonnées avec Claude."""
    try:
        update_job(job_id, status="running", progress=8, message="Envoi du transcript à Claude…")
        project = load_project(project_id)
        clips = project.get("clips") or []
        if not clips:
            raise RuntimeError("Lancez d'abord l'analyse de la vidéo.")

        update_job(job_id, progress=25, message="Claude relit les passages…")
        refined = viral.refine_with_claude(
            [dict(clip) for clip in clips],
            language=project.get("detected_language"),
        )

        # Les sélections faites à la main survivent à l'affinage.
        chosen = {clip["id"]: bool(clip.get("selected", True)) for clip in clips}
        for clip in refined:
            clip["selected"] = chosen.get(clip["id"], True)

        project["clips"] = refined
        save_project(project)
        update_job(
            job_id,
            status="done",
            progress=100,
            message=f"{len(refined)} passages renotés par Claude",
            result={"clips": refined},
        )
    except viral.RefineUnavailable as error:
        update_job(
            job_id,
            status="error",
            progress=100,
            message="L'affinage n'est pas disponible",
            error=str(error),
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Refine failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="L'affinage a échoué",
            error=str(error),
        )


def build_clips_worker(
    job_id: str, project_id: str, selection: list[str], mode: str
) -> None:
    """Découpe les passages retenus en autant de projets Cadence verticaux."""
    try:
        update_job(job_id, status="running", progress=2, message="Préparation des clips…")
        with CLIP_LOCK:
            parent = load_project(project_id)
            parent_folder = PROJECTS_DIR / project_id
            source = parent_folder / parent["source_file"]
            if not source.exists():
                def relay(state: dict[str, Any]) -> None:
                    update_job(
                        job_id,
                        progress=2 + state["progress"] * 0.02,
                        message=f"Image en cours de récupération… {state['progress']:.0f} %",
                    )

                source = wait_for_video(project_id, relay)
                parent = load_project(project_id)
            wanted = set(selection)
            clips = [clip for clip in (parent.get("clips") or []) if clip["id"] in wanted]
            if not clips:
                raise RuntimeError("Aucun passage sélectionné.")

            style = clip_style(parent.get("style") or DEFAULT_STYLE)
            created: list[dict[str, Any]] = []
            failed: list[dict[str, Any]] = []
            total = len(clips)

            for index, clip in enumerate(clips):
                label = f"Clip {index + 1} sur {total}"
                base = index / total
                share = 1.0 / total

                def at(fraction: float, message: str) -> None:
                    update_job(
                        job_id,
                        progress=3 + (base + share * fraction) * 94,
                        message=f"{label} · {message}",
                    )

                at(0.05, "repérage du sujet dans l'image…")
                spec = reframe.build_filter(
                    source,
                    float(clip["start"]),
                    float(clip["end"]),
                    int(parent.get("width") or 1920),
                    int(parent.get("height") or 1080),
                    mode,
                )

                child_id = uuid.uuid4().hex[:12]
                child_folder = PROJECTS_DIR / child_id
                child_folder.mkdir(parents=True, exist_ok=True)
                target = child_folder / "source.mp4"
                try:
                    # Les sous-titres sont préparés **avant** la découpe : le
                    # même appel FFmpeg sort le clip nu et le Short fini.
                    at(0.2, "report des sous-titres…")
                    cues = sort_and_clean_cues(
                        pipeline.slice_cues(
                            parent.get("cues") or [],
                            float(clip["start"]),
                            float(clip["end"]),
                        )
                    )
                    subtitled: Path | None = None
                    if cues:
                        fonts_dir = child_folder / "fonts"
                        fonts_dir.mkdir(exist_ok=True)
                        wanted = BUNDLED_FONTS.get(style.get("font"))
                        if wanted and (FONTS_DIR / wanted).exists():
                            shutil.copy2(FONTS_DIR / wanted, fonts_dir / wanted)
                        (child_folder / "subtitles.ass").write_text(
                            build_ass(cues, style, int(spec["width"]), int(spec["height"])),
                            encoding="utf-8",
                        )
                        exports_dir = child_folder / "exports"
                        exports_dir.mkdir(exist_ok=True)
                        title = str(clip.get("title") or parent.get("name") or "Clip")
                        subtitled = exports_dir / safe_export_name(
                            {"original_name": f"{title[:60]}.mp4"}, child_id[:4]
                        )

                    at(0.25, "découpe, recadrage et sous-titres…")
                    pipeline.cut_clip(
                        source.resolve(),
                        Path("source.mp4") if subtitled else target,
                        float(clip["start"]),
                        float(clip["end"]),
                        spec,
                        bool(parent.get("has_audio")),
                        lambda ratio: at(0.25 + 0.65 * ratio, "découpe, recadrage et sous-titres…"),
                        subtitled=Path("exports") / subtitled.name if subtitled else None,
                        cwd=child_folder,
                    )
                    at(0.92, "vignette…")
                    media = probe_media(target)
                    make_thumbnail(target, child_folder / "thumbnail.jpg", media["duration"])
                    make_waveform(target, child_folder / "waveform.png", media["has_audio"])

                    title = str(clip.get("title") or parent.get("name") or "Clip")
                    child = {
                        "id": child_id,
                        "kind": "clip",
                        "parent_id": project_id,
                        "name": title[:80],
                        "original_name": f"{title[:60]}.mp4",
                        "source_file": target.name,
                        "created_at": utc_now(),
                        "updated_at": utc_now(),
                        "detected_language": parent.get("detected_language"),
                        "language_probability": parent.get("language_probability"),
                        "cues": cues,
                        "style": dict(style),
                        "effect": parent.get("effect", "none"),
                        "quality": parent.get("quality", "balanced"),
                        "clip_meta": {
                            "moment_id": clip["id"],
                            "score": clip.get("score"),
                            "scores": clip.get("scores") or {},
                            "title": title,
                            "description": clip.get("description") or "",
                            "hashtags": clip.get("hashtags") or [],
                            "reason": clip.get("reason") or "",
                            "engine": clip.get("engine") or "local",
                            "source_start": round(float(clip["start"]), 3),
                            "source_end": round(float(clip["end"]), 3),
                            "source_url": parent.get("source_url") or "",
                            "reframe": spec.get("mode"),
                            "reframe_detail": spec.get("detail"),
                        },
                        **media,
                    }
                    if subtitled is not None and subtitled.exists():
                        child["exports"] = [
                            {
                                "filename": subtitled.name,
                                "created_at": utc_now(),
                                "size": subtitled.stat().st_size,
                            }
                        ]
                    save_project(child)
                    created.append(serialize_clip_project(child))
                except Exception as error:
                    shutil.rmtree(child_folder, ignore_errors=True)
                    app.logger.exception("Clip cut failed")
                    failed.append({"id": clip["id"], "title": clip.get("title"), "error": str(error)})

            if not created:
                raise RuntimeError(
                    failed[0]["error"] if failed else "Aucun clip n'a pu être produit."
                )

            parent["clip_children"] = [item["id"] for item in created] + [
                child for child in (parent.get("clip_children") or []) if child
            ]
            save_project(parent)

            message = f"{len(created)} clip{'s' if len(created) > 1 else ''} prêt"
            if failed:
                message += f", {len(failed)} en échec"
            update_job(
                job_id,
                status="done",
                progress=100,
                message=message,
                result={"clips": created, "failed": failed},
            )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Clip build failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="La découpe a échoué",
            error=str(error),
        )


def publish_worker(
    job_id: str,
    parent_id: str,
    clip_ids: list[str],
    schedule: dict[str, Any],
) -> None:
    """Exporte les clips puis les dépose programmés dans YouTube Automate."""
    try:
        update_job(job_id, status="running", progress=2, message="Vérification de YouTube Automate…")
        state = publish.status(BASE_DIR, schedule.get("port") or publish.DEFAULT_PORT)
        if not state["ready"]:
            raise RuntimeError(state["reason"])

        items: list[dict[str, Any]] = []
        total = max(1, len(clip_ids))
        for index, clip_id in enumerate(clip_ids):
            project = load_project(clip_id)
            meta = project.get("clip_meta") or {}
            label = f"Clip {index + 1} sur {total}"
            folder = PROJECTS_DIR / clip_id

            existing = sorted(
                (folder / "exports").glob("*.mp4"),
                key=lambda item: item.stat().st_mtime,
                reverse=True,
            ) if (folder / "exports").exists() else []

            if existing and not schedule.get("force_export"):
                update_job(job_id, progress=3 + (index / total) * 80, message=f"{label} · export déjà prêt")
                exported = existing[0]
            else:
                # Un export par clip, chacun sur sa tranche de la barre.
                floor = 3.0 + (index / total) * 80.0
                ceiling = 3.0 + ((index + 1) / total) * 80.0
                update_job(job_id, progress=floor, message=f"{label} · incrustation des sous-titres…")
                result = run_render(job_id, clip_id, floor=floor, ceiling=ceiling)
                exported = Path(result["path"])

            items.append(
                {
                    "path": str(exported),
                    "title": meta.get("title") or project.get("name") or "Clip",
                    "description": meta.get("description") or "",
                    "tags": meta.get("hashtags") or [],
                    "project_id": clip_id,
                }
            )

        update_job(job_id, progress=86, message="Transfert vers YouTube Automate…")
        outcome = publish.send(
            items,
            root=BASE_DIR,
            port=schedule.get("port") or publish.DEFAULT_PORT,
            start=schedule.get("start"),
            hour=schedule.get("hour"),
            minute=schedule.get("minute"),
            interval_days=schedule.get("interval_days"),
            per_day=schedule.get("per_day"),
        )

        for item in items:
            try:
                project = load_project(item["project_id"])
                project.setdefault("clip_meta", {})
                project["clip_meta"]["published_to_queue"] = utc_now()
                save_project(project)
            except Exception:
                pass

        count = len(outcome["sent"])
        message = f"{count} clip{'s' if count > 1 else ''} dans la file de publication"
        if outcome["failed"]:
            message += f", {len(outcome['failed'])} en échec"
        update_job(job_id, status="done", progress=100, message=message, result=outcome)
    except publish.PublishError as error:
        update_job(
            job_id,
            status="error",
            progress=100,
            message="Le transfert a échoué",
            error=str(error),
        )
    except Exception as error:  # pragma: no cover - reported to the UI
        app.logger.exception("Publish failed")
        update_job(
            job_id,
            status="error",
            progress=100,
            message="Le transfert a échoué",
            error=str(error),
        )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.after_request
def add_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    return jsonify(error="La vidéo dépasse la limite de 4 Go."), 413


@app.errorhandler(HTTPException)
def http_error(error: HTTPException):
    if request.path.startswith("/api/"):
        return jsonify(error=error.description or error.name), error.code
    return error


@app.errorhandler(Exception)
def unexpected_error(error: Exception):
    app.logger.exception("Unhandled error")
    if request.path.startswith("/api/"):
        return jsonify(error="Une erreur interne est survenue."), 500
    raise error


@app.get("/")
def index():
    return send_from_directory(WEB_DIR, "index.html", max_age=0)


@app.get("/<path:filename>")
def static_files(filename: str):
    if filename.startswith("api/"):
        abort(404)
    target = (WEB_DIR / filename).resolve()
    try:
        target.relative_to(WEB_DIR.resolve())
    except ValueError:
        abort(404)
    if not target.exists() or not target.is_file():
        abort(404)
    return send_from_directory(WEB_DIR, filename, conditional=True, max_age=0)


@app.get("/api/health")
def health():
    ffmpeg_ok = shutil.which(FFMPEG) is not None or Path(FFMPEG).exists()
    fonts = [{**font, "scale": round(font_size_correction(font["name"]), 4)} for font in FONTS]
    return jsonify(
        {
            "ok": ffmpeg_ok,
            "version": VERSION,
            "ffmpeg": ffmpeg_ok,
            "whisper": whisper_available(),
            "models": model_status(),
            "languages": LANGUAGES,
            "fonts": fonts,
            "effects": EFFECTS,
            "qualities": QUALITIES,
            "limits": {"max_upload": MAX_UPLOAD_BYTES},
        }
    )


@app.get("/api/projects")
def list_projects():
    items = []
    for folder in PROJECTS_DIR.iterdir():
        if not folder.is_dir() or not PROJECT_ID_RE.match(folder.name):
            continue
        try:
            project = load_project(folder.name)
        except Exception:
            continue
        items.append(serialize_project(project, full=False))
    items.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
    return jsonify(projects=items[:24])


@app.post("/api/projects")
def create_project():
    upload = request.files.get("video")
    if upload is None or not upload.filename:
        return jsonify(error="Aucun fichier vidéo reçu."), 400
    original_name = Path(upload.filename).name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        return (
            jsonify(
                error="Format non pris en charge. Utilisez MP4, MOV, MKV, WEBM, AVI ou M4V."
            ),
            415,
        )

    project_id = uuid.uuid4().hex[:12]
    folder = PROJECTS_DIR / project_id
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / f"source{extension}"
    try:
        upload.save(source)
        if source.stat().st_size == 0:
            raise RuntimeError("Le fichier reçu est vide.")
        info = probe_media(source)
        make_thumbnail(source, folder / "thumbnail.jpg", info["duration"])
        make_waveform(source, folder / "waveform.png", info["has_audio"])
        project = {
            "id": project_id,
            "name": Path(original_name).stem[:80] or "Vidéo sans titre",
            "original_name": original_name,
            "source_file": source.name,
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "detected_language": None,
            "language_probability": None,
            "cues": [],
            "style": dict(DEFAULT_STYLE),
            "effect": "none",
            "quality": "balanced",
            **info,
        }
        save_project(project)
        return jsonify(project=serialize_project(project)), 201
    except Exception as error:
        shutil.rmtree(folder, ignore_errors=True)
        app.logger.exception("Upload failed")
        return jsonify(error=f"Impossible d'importer cette vidéo : {error}"), 422


@app.get("/api/projects/<project_id>")
def get_project(project_id: str):
    project = load_project(project_id)
    return jsonify(project=serialize_project(project))


@app.patch("/api/projects/<project_id>")
def update_project(project_id: str):
    project = load_project(project_id)
    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data.get("name") or "").strip()[:80]
        if name:
            project["name"] = name
    if "cues" in data:
        raw_cues = data.get("cues")
        if not isinstance(raw_cues, list):
            return jsonify(error="Format de sous-titres invalide."), 400
        project["cues"] = sort_and_clean_cues(raw_cues, drop_empty=False)
    if "style" in data:
        project["style"] = sanitize_style(data.get("style"))
    if "effect" in data:
        effect = str(data.get("effect") or "none")
        if effect not in EFFECTS:
            return jsonify(error="Effet inconnu."), 400
        project["effect"] = effect
    if "quality" in data:
        quality = str(data.get("quality") or "balanced")
        if quality not in QUALITIES:
            return jsonify(error="Qualité inconnue."), 400
        project["quality"] = quality

    save_project(project)
    return jsonify(project=serialize_project(project))


@app.delete("/api/projects/<project_id>")
def delete_project(project_id: str):
    folder = project_dir(project_id)
    if not folder.exists():
        abort(404)
    shutil.rmtree(folder, ignore_errors=True)
    return jsonify(ok=True)


@app.post("/api/projects/<project_id>/transcribe")
def transcribe(project_id: str):
    project = load_project(project_id)
    if not project.get("has_audio"):
        return jsonify(error="Cette vidéo ne contient aucune piste audio."), 422
    if not whisper_available():
        return (
            jsonify(
                error="Le moteur de transcription n'est pas installé. Consultez le README pour l'activer."
            ),
            503,
        )
    data = request.get_json(silent=True) or {}
    language = str(data.get("language") or "auto")
    if language not in LANGUAGES:
        return jsonify(error="Langue non prise en charge."), 400
    model_name = str(data.get("model") or "base")
    if model_name not in MODELS:
        return jsonify(error="Modèle de transcription inconnu."), 400

    job = create_job("transcription", project_id)
    thread = threading.Thread(
        target=transcribe_worker,
        args=(job["id"], project_id, language, model_name),
        daemon=True,
        name=f"transcribe-{project_id}",
    )
    thread.start()
    return jsonify(job=public_job(job)), 202


@app.post("/api/projects/<project_id>/export")
def export_project(project_id: str):
    load_project(project_id)
    job = create_job("export", project_id)
    thread = threading.Thread(
        target=render_worker,
        args=(job["id"], project_id),
        daemon=True,
        name=f"export-{project_id}",
    )
    thread.start()
    return jsonify(job=public_job(job)), 202


@app.get("/api/jobs/<job_id>")
def job_status(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        abort(404)
    return jsonify(job=public_job(job))


@app.get("/api/projects/<project_id>/media")
def project_media(project_id: str):
    project = load_project(project_id)
    source = PROJECTS_DIR / project_id / project["source_file"]
    if not source.exists():
        abort(404)
    return send_file(source, conditional=True, max_age=0)


@app.get("/api/projects/<project_id>/thumbnail")
def project_thumbnail(project_id: str):
    load_project(project_id)
    target = PROJECTS_DIR / project_id / "thumbnail.jpg"
    if not target.exists():
        abort(404)
    return send_file(target, mimetype="image/jpeg", conditional=True, max_age=0)


@app.get("/api/projects/<project_id>/waveform")
def project_waveform(project_id: str):
    load_project(project_id)
    target = PROJECTS_DIR / project_id / "waveform.png"
    if not target.exists():
        abort(404)
    return send_file(target, mimetype="image/png", conditional=True, max_age=0)


@app.get("/api/projects/<project_id>/subtitles.srt")
def download_srt(project_id: str):
    project = load_project(project_id)
    content = srt_text(project["cues"])
    response = app.response_class(content, mimetype="application/x-subrip")
    filename = f"{re.sub(r'[^A-Za-z0-9_-]+', '-', project['name'])[:50] or 'sous-titres'}.srt"
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@app.post("/api/projects/<project_id>/subtitles/import")
def import_subtitles(project_id: str):
    project = load_project(project_id)
    upload = request.files.get("file")
    if upload is None:
        return jsonify(error="Aucun fichier de sous-titres reçu."), 400
    raw = upload.read(4 * 1024 * 1024)
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1", errors="replace")
    cues = parse_subtitles(content)
    if not cues:
        return jsonify(error="Aucun sous-titre lisible dans ce fichier SRT/VTT."), 422
    project["cues"] = cues
    project["detected_language"] = None
    project["language_probability"] = None
    save_project(project)
    return jsonify(project=serialize_project(project), cue_count=len(cues))


@app.get("/api/projects/<project_id>/exports/<path:filename>")
def download_export(project_id: str, filename: str):
    load_project(project_id)
    folder = PROJECTS_DIR / project_id / "exports"
    target = (folder / filename).resolve()
    try:
        target.relative_to(folder.resolve())
    except ValueError:
        abort(404)
    if not target.exists() or not target.is_file():
        abort(404)
    return send_file(
        target,
        mimetype="video/mp4",
        as_attachment=True,
        download_name=filename,
        conditional=True,
        max_age=0,
    )


@app.get("/api/projects/<project_id>/exports")
def list_exports(project_id: str):
    project = load_project(project_id)
    data = serialize_project(project)
    return jsonify(exports=data["exports"])


# ---------------------------------------------------------------------------
# Routes de l'atelier de clips
# ---------------------------------------------------------------------------


@app.get("/api/clips/studio")
def clips_studio():
    """Tout ce dont la page a besoin pour s'ouvrir : capacités et services."""
    return jsonify(
        {
            "ingest": {
                "available": pipeline.ytdlp_available(),
                "reason": ""
                if pipeline.ytdlp_available()
                else "yt-dlp n'est pas installé. Installez-le avec : python -m pip install yt-dlp",
            },
            "whisper": whisper_available(),
            "models": model_status(),
            "languages": LANGUAGES,
            "presets": CLIP_PRESETS,
            "reframe": [
                {"id": key, "label": label} for key, label in reframe.MODES.items()
            ],
            "tracking": reframe.opencv_available(),
            "encoder": {"label": encoder.label(), "hardware": encoder.is_hardware()},
            "refine": viral.refine_available(),
            "publish": publish.status(BASE_DIR),
        }
    )


@app.get("/api/settings")
def get_settings():
    """Réglages visibles par l'interface. La clé n'est jamais renvoyée en clair."""
    return jsonify(settings=config.public())


@app.post("/api/settings")
def post_settings():
    """Enregistre la clé d'API dans `data/settings.json`.

    Le serveur n'écoute que sur 127.0.0.1 et le fichier reste sur la machine :
    la clé ne part nulle part, sauf vers l'API d'Anthropic quand l'utilisateur
    lance lui-même un affinage.
    """
    data = request.get_json(silent=True) or {}
    changes: dict[str, Any] = {}

    if "anthropic_api_key" in data:
        key = str(data.get("anthropic_api_key") or "").strip()
        # Une clé collée depuis la console arrive parfois avec des guillemets
        # ou un « ANTHROPIC_API_KEY= » collé devant.
        key = key.strip("'\"").removeprefix("ANTHROPIC_API_KEY=").strip().strip("'\"")
        if key and len(key) < 20:
            return jsonify(error="Cette clé est trop courte pour être valide."), 400
        if key and not key.startswith(config.KEY_PREFIX):
            return (
                jsonify(
                    error=f"Une clé Anthropic commence par « {config.KEY_PREFIX} ». "
                    "Vérifiez que vous avez copié la clé entière."
                ),
                400,
            )
        changes["anthropic_api_key"] = key

    if "refine_model" in data:
        changes["refine_model"] = str(data.get("refine_model") or "").strip()

    if not changes:
        return jsonify(error="Aucun réglage reconnu."), 400

    config.save(changes)
    return jsonify(settings=config.public(), refine=viral.refine_available())


@app.post("/api/clips/probe")
def clips_probe():
    """Titre et durée d'un lien, pour confirmer avant de télécharger."""
    data = request.get_json(silent=True) or {}
    url = str(data.get("url") or "").strip()
    if not pipeline.looks_like_url(url):
        return jsonify(error="Collez l'adresse complète d'une vidéo (https://…)."), 400
    try:
        return jsonify(info=pipeline.probe_url(url))
    except pipeline.IngestError as error:
        return jsonify(error=str(error)), 422


@app.post("/api/clips/import")
def clips_import():
    """Lance le téléchargement d'un lien dans un nouveau projet."""
    data = request.get_json(silent=True) or {}
    url = str(data.get("url") or "").strip()
    if not pipeline.looks_like_url(url):
        return jsonify(error="Collez l'adresse complète d'une vidéo (https://…)."), 400
    if not pipeline.ytdlp_available():
        return (
            jsonify(
                error="yt-dlp n'est pas installé. Installez-le avec : python -m pip install yt-dlp"
            ),
            503,
        )

    language = str(data.get("language") or "auto")
    if language not in LANGUAGES:
        language = "auto"

    project_id = uuid.uuid4().hex[:12]
    job = create_job("ingest", project_id)
    threading.Thread(
        target=ingest_worker,
        args=(job["id"], project_id, url, language),
        daemon=True,
        name=f"ingest-{project_id}",
    ).start()
    return jsonify(job=public_job(job), project_id=project_id), 202


@app.post("/api/projects/<project_id>/analyze")
def analyze_project(project_id: str):
    """Transcrit si nécessaire, puis cherche les passages les plus viraux."""
    load_project(project_id)
    data = request.get_json(silent=True) or {}

    preset = str(data.get("preset") or "auto")
    if preset not in viral.PRESETS:
        return jsonify(error="Palier de durée inconnu."), 400
    language = str(data.get("language") or "auto")
    if language not in LANGUAGES:
        return jsonify(error="Langue non prise en charge."), 400
    model_name = str(data.get("model") or "base")
    if model_name not in MODELS:
        return jsonify(error="Modèle de transcription inconnu."), 400

    options = {
        "preset": preset,
        "language": language,
        "model": model_name,
        "limit": int(clamp_number(data.get("limit"), 1, 20, 8)),
        "keywords": str(data.get("keywords") or "")[:120],
    }

    job = create_job("analyze", project_id)
    threading.Thread(
        target=analyze_worker,
        args=(job["id"], project_id, options),
        daemon=True,
        name=f"analyze-{project_id}",
    ).start()
    return jsonify(job=public_job(job)), 202


@app.get("/api/projects/<project_id>/clips")
def get_clips(project_id: str):
    """Passages trouvés, et clips déjà produits à partir d'eux."""
    project = load_project(project_id)
    children = []
    for child_id in project.get("clip_children") or []:
        try:
            children.append(serialize_clip_project(load_project(child_id)))
        except Exception:
            continue
    return jsonify(
        clips=project.get("clips") or [],
        children=children,
        preset=project.get("clip_preset") or "auto",
        keywords=project.get("clip_keywords") or "",
        project=serialize_project(project, full=False),
        cue_count=len(project.get("cues") or []),
    )


@app.patch("/api/projects/<project_id>/clips/<clip_id>")
def update_clip(project_id: str, clip_id: str):
    """Retouche un passage : titre, description, hashtags, bornes, sélection."""
    project = load_project(project_id)
    clips = project.get("clips") or []
    found = next((clip for clip in clips if clip.get("id") == clip_id), None)
    if found is None:
        abort(404)
    data = request.get_json(silent=True) or {}

    if "title" in data:
        found["title"] = str(data.get("title") or "").strip()[:95] or found["title"]
    if "description" in data:
        found["description"] = str(data.get("description") or "")[:4800]
    if "hashtags" in data:
        raw = data.get("hashtags")
        if isinstance(raw, str):
            raw = re.split(r"[,\s]+", raw)
        tags = [
            re.sub(r"[^0-9A-Za-zÀ-ÿ_]", "", str(tag)).lower()
            for tag in (raw or [])
        ]
        found["hashtags"] = [tag for tag in tags if len(tag) >= 3][:10]
    if "selected" in data:
        found["selected"] = boolean(data.get("selected"), True)
    duration = float(project.get("duration") or 0)
    if "start" in data or "end" in data:
        start = clamp_number(data.get("start", found["start"]), 0, max(0.1, duration), found["start"])
        end = clamp_number(data.get("end", found["end"]), 0, max(0.1, duration), found["end"])
        if end - start < 2.0:
            return jsonify(error="Un clip doit durer au moins deux secondes."), 400
        found["start"] = round(start, 3)
        found["end"] = round(end, 3)
        found["duration"] = round(end - start, 2)

    save_project(project)
    return jsonify(clip=found)


@app.post("/api/projects/<project_id>/clips/refine")
def refine_clips(project_id: str):
    """Demande à Claude de renoter les passages et d'écrire les métadonnées."""
    load_project(project_id)
    state = viral.refine_available()
    if not state["available"]:
        return jsonify(error=state["reason"]), 503

    job = create_job("refine", project_id)
    threading.Thread(
        target=refine_worker,
        args=(job["id"], project_id),
        daemon=True,
        name=f"refine-{project_id}",
    ).start()
    return jsonify(job=public_job(job)), 202


@app.post("/api/projects/<project_id>/clips/build")
def build_clips(project_id: str):
    """Découpe les passages retenus en projets Cadence verticaux."""
    project = load_project(project_id)
    data = request.get_json(silent=True) or {}

    available = {clip["id"] for clip in (project.get("clips") or [])}
    raw_ids = data.get("ids")
    if isinstance(raw_ids, list) and raw_ids:
        selection = [str(item) for item in raw_ids if str(item) in available]
    else:
        selection = [
            clip["id"]
            for clip in (project.get("clips") or [])
            if clip.get("selected", True)
        ]
    if not selection:
        return jsonify(error="Sélectionnez au moins un passage."), 400
    if len(selection) > 20:
        return jsonify(error="Vingt clips au maximum par découpe."), 400

    mode = str(data.get("reframe") or "auto")
    if mode not in reframe.MODES:
        return jsonify(error="Mode de recadrage inconnu."), 400

    job = create_job("clips", project_id)
    threading.Thread(
        target=build_clips_worker,
        args=(job["id"], project_id, selection, mode),
        daemon=True,
        name=f"clips-{project_id}",
    ).start()
    return jsonify(job=public_job(job)), 202


@app.post("/api/clips/publish")
def publish_clips():
    """Exporte les clips et les programme dans YouTube Automate."""
    data = request.get_json(silent=True) or {}
    raw_ids = data.get("ids")
    if not isinstance(raw_ids, list) or not raw_ids:
        return jsonify(error="Sélectionnez au moins un clip."), 400
    if len(raw_ids) > 20:
        return jsonify(error="Vingt clips au maximum par envoi."), 400

    clip_ids: list[str] = []
    parent_id = ""
    for item in raw_ids:
        clip_id = str(item)
        if not PROJECT_ID_RE.match(clip_id):
            return jsonify(error="Identifiant de clip invalide."), 400
        child = load_project(clip_id)
        parent_id = parent_id or str(child.get("parent_id") or "")
        clip_ids.append(clip_id)

    schedule = {
        "start": str(data.get("start") or "") or None,
        "hour": int(clamp_number(data.get("hour"), 0, 23, 8)) if "hour" in data else None,
        "minute": int(clamp_number(data.get("minute"), 0, 59, 30)) if "minute" in data else None,
        "interval_days": int(clamp_number(data.get("interval_days"), 1, 30, 1))
        if "interval_days" in data
        else None,
        "per_day": int(clamp_number(data.get("per_day"), 1, publish.MAX_PER_DAY, 1))
        if "per_day" in data
        else None,
        "force_export": boolean(data.get("force_export"), False),
    }

    job = create_job("publish", parent_id or clip_ids[0])
    threading.Thread(
        target=publish_worker,
        args=(job["id"], parent_id, clip_ids, schedule),
        daemon=True,
        name="publish-clips",
    ).start()
    return jsonify(job=public_job(job)), 202


def find_available_port(host: str, preferred: int, attempts: int = 20) -> int:
    for port in range(preferred, preferred + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(
        f"Aucun port disponible entre {preferred} et {preferred + attempts - 1}."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Cadence — studio de sous-titres local")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--open", action="store_true", help="Ouvrir le navigateur au démarrage")
    args = parser.parse_args()

    port = find_available_port(args.host, args.port)
    if port != args.port:
        print(f"  Le port {args.port} était occupé, utilisation du port {port}.")

    # La détection de l'encodeur matériel demande quelques secondes de tests :
    # on la lance tout de suite, en fond, pour qu'elle soit finie bien avant le
    # premier export.
    threading.Thread(target=encoder.detect, daemon=True, name="encoder-probe").start()

    url = f"http://{args.host}:{port}"
    print("")
    print("  CADENCE — Studio de sous-titres")
    print(f"  Application locale : {url}")
    print(f"  Transcription      : {'prête' if whisper_available() else 'indisponible'}")
    print("  Arrêt              : Ctrl + C")
    print("")
    if args.open:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(
        host=args.host,
        port=port,
        debug=False,
        threaded=True,
        use_reloader=False,
    )


if __name__ == "__main__":
    main()
