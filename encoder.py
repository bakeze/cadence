"""Choix de l'encodeur vidéo : matériel si la machine en a un, CPU sinon.

Encoder 20 secondes de 1080×1920 coûte environ 18 secondes de processeur avec
libx264. Les cartes graphiques — et les puces Intel intégrées — savent le faire
deux à quatre fois plus vite, gratuitement, sans rien installer : FFmpeg expose
déjà `h264_qsv` (Intel), `h264_nvenc` (NVIDIA) et `h264_amf` (AMD).

FFmpeg *liste* ces encodeurs même quand le matériel est absent : la seule
manière fiable de savoir est d'en encoder une image. On le fait une fois au
démarrage, on garde le résultat.
"""

from __future__ import annotations

import shutil
import subprocess
import threading
from typing import Any

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Par ordre de préférence. `global_quality` et `cq` jouent le rôle du CRF :
# plus le nombre est bas, meilleure est l'image.
CANDIDATES: tuple[dict[str, Any], ...] = (
    {
        "name": "h264_nvenc",
        "label": "NVIDIA NVENC",
        "quality_flag": "-cq",
        "presets": {"fast": "p1", "balanced": "p4", "high": "p6", "max": "p7"},
        "extra": ["-rc", "vbr", "-tune", "hq"],
    },
    {
        "name": "h264_qsv",
        "label": "Intel Quick Sync",
        "quality_flag": "-global_quality",
        "presets": {"fast": "veryfast", "balanced": "medium", "high": "slow", "max": "slower"},
        "extra": ["-look_ahead", "0"],
    },
    {
        "name": "h264_amf",
        "label": "AMD AMF",
        "quality_flag": "-qp_i",
        "presets": {"fast": "speed", "balanced": "balanced", "high": "quality", "max": "quality"},
        "extra": ["-rc", "cqp"],
    },
)

CPU = {
    "name": "libx264",
    "label": "Processeur (libx264)",
    "quality_flag": "-crf",
    "presets": {"fast": "veryfast", "balanced": "medium", "high": "slow", "max": "slower"},
    "extra": [],
    "hardware": False,
}

_LOCK = threading.Lock()
_CHOSEN: dict[str, Any] | None = None


def _works(name: str) -> bool:
    """Encode une seconde de mire : le seul test qui ne mente pas."""
    try:
        result = subprocess.run(
            [
                FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=0.2",
                "-c:v", name, "-f", "null", "-",
            ],
            capture_output=True,
            timeout=25,
            creationflags=NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def detect(force: bool = False) -> dict[str, Any]:
    """Meilleur encodeur utilisable sur cette machine. Testé une seule fois."""
    global _CHOSEN
    with _LOCK:
        if _CHOSEN is not None and not force:
            return _CHOSEN
        for candidate in CANDIDATES:
            if _works(candidate["name"]):
                _CHOSEN = {**candidate, "hardware": True}
                break
        else:
            _CHOSEN = dict(CPU)
        return _CHOSEN


def args(quality: str = "balanced", crf: int = 20, pix_fmt: str = "yuv420p") -> list[str]:
    """Arguments FFmpeg pour encoder, adaptés à l'encodeur retenu.

    `crf` garde son sens habituel : la valeur est transposée vers l'échelle de
    l'encodeur matériel, qui tolère un peu moins de finesse que libx264.
    """
    chosen = detect()
    preset = chosen["presets"].get(quality, chosen["presets"]["balanced"])
    command = ["-c:v", chosen["name"], "-preset", preset]

    if chosen["name"] == "h264_amf":
        # AMF nomme son réglage « quality », pas « preset ».
        command = ["-c:v", chosen["name"], "-quality", preset]

    # Les encodeurs matériels rendent une image un peu moins dense à qualité
    # nominale égale : on leur demande deux crans de mieux pour compenser.
    value = crf if not chosen["hardware"] else max(1, crf - 2)
    command += [chosen["quality_flag"], str(value), *chosen["extra"]]

    if chosen["name"] == "h264_qsv":
        # QSV n'accepte que le NV12 en entrée : la conversion est explicite,
        # sinon FFmpeg refuse les formats issus des filtres.
        command += ["-pix_fmt", "nv12"]
    else:
        command += ["-pix_fmt", pix_fmt]
    return command


def label() -> str:
    chosen = detect()
    return chosen["label"]


def is_hardware() -> bool:
    return bool(detect()["hardware"])
