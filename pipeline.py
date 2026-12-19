"""Récupération d'une vidéo par son lien, et découpe des clips.

Deux opérations lourdes, séparées du serveur :

* `download` — yt-dlp récupère la vidéo d'un lien (YouTube et les autres sites
  qu'il gère) et la dépose dans le dossier du projet ;
* `cut_clip` — FFmpeg extrait un passage, le recadre au format vertical, et en
  fait la source d'un projet Cadence à part entière.

`slice_cues` fait le pont entre les deux mondes : le transcript de la vidéo
longue est recalé sur le temps du clip, pour que les sous-titres mot à mot
soient déjà en place quand l'éditeur s'ouvre.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable

import encoder

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# La vidéo source n'a pas besoin de dépasser le 1080p : les clips sortent en
# 1080×1920, et télécharger du 4K ne ferait qu'allonger l'attente.
FORMAT_SELECTOR = (
    "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/"
    "bv*[height<=1080]+ba/"
    "b[height<=1080][ext=mp4]/"
    "b[height<=1080]/b"
)

# L'analyse ne regarde que le son : télécharger 6 Mo d'audio au lieu de 60 Mo
# de vidéo fait gagner l'essentiel de l'attente avant de voir les passages.
AUDIO_SELECTOR = "bestaudio[ext=m4a]/bestaudio/best"

URL_RE = re.compile(r"^https?://", re.I)

# Une phrase se ferme sur une ponctuation finale, un silence, ou au bout de 10 s.
CAPTION_GAP = 0.7
CAPTION_MAX_SPAN = 10.0
SENTENCE_END = re.compile(r"[.!?…]['\"»)\]]*$")


class IngestError(RuntimeError):
    """Échec du téléchargement, avec un message destiné à l'utilisateur."""


def looks_like_url(value: str) -> bool:
    return bool(URL_RE.match((value or "").strip()))


def ytdlp_available() -> bool:
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        return False
    return True


# ---------------------------------------------------------------------------
# Téléchargement
# ---------------------------------------------------------------------------


def _friendly_download_error(message: str) -> str:
    lowered = message.lower()
    if "private" in lowered or "login" in lowered or "sign in" in lowered:
        return "Cette vidéo est privée ou demande une connexion."
    if "unavailable" in lowered or "removed" in lowered:
        return "Cette vidéo n'est plus disponible."
    if "age" in lowered and "restrict" in lowered:
        return "Cette vidéo est réservée aux adultes et ne peut pas être récupérée."
    if "unsupported url" in lowered or "no video" in lowered:
        return "Ce lien n'est pas reconnu. Collez l'adresse d'une vidéo."
    if "copyright" in lowered or "blocked" in lowered:
        return "Cette vidéo est bloquée dans ce pays."
    if "ffmpeg" in lowered:
        return "FFmpeg est nécessaire pour assembler la vidéo et l'audio."
    return message.strip() or "Le téléchargement a échoué."


def probe_url(url: str) -> dict[str, Any]:
    """Lit le titre et la durée d'un lien sans rien télécharger."""
    if not ytdlp_available():
        raise IngestError(
            "yt-dlp n'est pas installé. Installez-le avec : python -m pip install yt-dlp"
        )
    import yt_dlp

    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    try:
        with yt_dlp.YoutubeDL(options) as handle:
            info = handle.extract_info(url, download=False)
    except Exception as error:  # yt-dlp lève ses propres types
        raise IngestError(_friendly_download_error(str(error))) from error

    if info.get("_type") == "playlist":
        entries = [entry for entry in (info.get("entries") or []) if entry]
        info = entries[0] if entries else info

    return {
        "title": str(info.get("title") or "")[:200],
        "duration": float(info.get("duration") or 0.0),
        "uploader": str(info.get("uploader") or info.get("channel") or "")[:120],
        "webpage_url": str(info.get("webpage_url") or url),
        "thumbnail": str(info.get("thumbnail") or ""),
        "extractor": str(info.get("extractor_key") or ""),
    }


# ---------------------------------------------------------------------------
# Sous-titres déjà présents sur la plateforme
# ---------------------------------------------------------------------------


def _pick_caption_track(info: dict[str, Any], language: str = "auto") -> tuple[Any, str, str] | None:
    """Choisit la meilleure piste de sous-titres déjà publiée avec la vidéo.

    Les sous-titres **automatiques** de YouTube sont préférés aux sous-titres
    manuels : eux seuls portent un minutage **par mot**, et c'est précisément ce
    dont vivent les sous-titres animés de Cadence. Les pistes manuelles n'ont
    qu'un minutage par phrase, suffisant mais moins précis.
    """
    auto = info.get("automatic_captions") or {}
    manual = info.get("subtitles") or {}
    spoken = str(info.get("language") or "").split("-")[0]

    wanted: list[str] = []
    if language and language != "auto":
        wanted.append(language)
    if spoken:
        wanted.append(spoken)

    for source, kind in ((auto, "auto"), (manual, "manuel")):
        codes = list(source.keys())
        # Une piste traduite automatiquement (« en-fr ») vaut moins que
        # l'originale : on ne prend que les codes simples.
        plain = [code for code in codes if "-" not in code or code.lower().startswith(tuple(wanted))]
        order = [code for code in wanted if code in source] + [c for c in plain if c not in wanted]
        for code in order:
            track = next((f for f in source[code] if f.get("ext") == "json3"), None)
            if track and track.get("url"):
                return track, code, kind
    return None


def _parse_json3(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Transforme le format json3 de YouTube en segments façon Whisper.

    Les sous-titres automatiques défilent : chaque ligne est réémise enrichie du
    mot suivant, marquée `aAppend`. On ignore ces répétitions et on ne garde que
    la première apparition de chaque mot, avec son instant propre.
    """
    words: list[dict[str, Any]] = []
    for event in payload.get("events") or []:
        if event.get("aAppend"):
            continue
        base = float(event.get("tStartMs") or 0) / 1000.0
        for seg in event.get("segs") or []:
            text = str(seg.get("utf8") or "").strip()
            if not text:
                continue
            words.append({"text": text, "start": base + float(seg.get("tOffsetMs") or 0) / 1000.0})

    if not words:
        return []

    words.sort(key=lambda item: item["start"])
    # YouTube ne donne pas de fin de mot : on la déduit du mot suivant, bornée
    # pour qu'un silence ne fasse pas traîner un mot pendant dix secondes.
    for index, word in enumerate(words):
        following = words[index + 1]["start"] if index + 1 < len(words) else word["start"] + 0.4
        word["end"] = min(following, word["start"] + 1.2)
        if word["end"] <= word["start"]:
            word["end"] = word["start"] + 0.08

    segments: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []

    def flush() -> None:
        if not current:
            return
        segments.append(
            {
                "start": current[0]["start"],
                "end": current[-1]["end"],
                "text": " ".join(word["text"] for word in current),
                "words": [dict(word) for word in current],
            }
        )
        current.clear()

    for index, word in enumerate(words):
        current.append(word)
        following = words[index + 1] if index + 1 < len(words) else None
        span = word["end"] - current[0]["start"]
        gap = (following["start"] - word["end"]) if following else 99.0
        if SENTENCE_END.search(word["text"]) or gap > CAPTION_GAP or span > CAPTION_MAX_SPAN:
            flush()
    flush()
    return segments


def fetch_captions(info: dict[str, Any], language: str = "auto") -> dict[str, Any] | None:
    """Récupère les sous-titres publiés avec la vidéo, s'il y en a.

    Rend `{"segments": [...], "language": "en", "kind": "auto"}`, ou `None` s'il
    n'y a rien d'exploitable — auquel cas l'appelant repasse par Whisper.
    """
    picked = _pick_caption_track(info, language)
    if picked is None:
        return None
    track, code, kind = picked
    try:
        request = urllib.request.Request(
            track["url"], headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"}
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError, ValueError):
        return None

    segments = _parse_json3(payload)
    if len(segments) < 2:
        return None
    return {"segments": segments, "language": code, "kind": kind}


def _size(octets: float) -> str:
    """Taille lisible : une vidéo de 200 Ko ne doit pas s'afficher « 0 Mo »."""
    if octets >= 1_000_000_000:
        return f"{octets / 1_000_000_000:.1f} Go"
    if octets >= 10_000_000:
        return f"{octets / 1_000_000:.0f} Mo"
    if octets >= 1_000_000:
        return f"{octets / 1_000_000:.1f} Mo"
    return f"{octets / 1000:.0f} Ko"


def _ytdl_options(folder: Path, hook: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "noprogress": True,
        "progress_hooks": [hook],
        "retries": 3,
        "fragment_retries": 3,
        "concurrent_fragment_downloads": 4,
        "ffmpeg_location": str(Path(FFMPEG).parent) if Path(FFMPEG).is_file() else None,
    }
    return {key: value for key, value in options.items() if value is not None}


def download_audio(
    url: str,
    folder: Path,
    progress: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Récupère la bande son seule, et les infos de la vidéo avec.

    C'est tout ce dont l'analyse a besoin : six mégaoctets au lieu de soixante,
    et les passages s'affichent pendant que l'image finit d'arriver en fond.
    """
    if not ytdlp_available():
        raise IngestError(
            "yt-dlp n'est pas installé. Installez-le avec : python -m pip install yt-dlp"
        )
    import yt_dlp

    folder.mkdir(parents=True, exist_ok=True)
    for stale in folder.glob("audio_source.*"):
        stale.unlink(missing_ok=True)

    streams: dict[str, tuple[float, float]] = {}

    def hook(status: dict[str, Any]) -> None:
        if progress is None or status.get("status") != "downloading":
            return
        key = str(status.get("filename") or "flux")
        total = float(status.get("total_bytes") or status.get("total_bytes_estimate") or 0)
        streams[key] = (float(status.get("downloaded_bytes") or 0), total)
        done = sum(value[0] for value in streams.values())
        expected = sum(value[1] for value in streams.values())
        ratio = (done / expected) if expected else 0.0
        progress(min(0.9, ratio * 0.9), f"Récupération du son… {_size(done)}")

    options = {
        **_ytdl_options(folder, hook),
        "format": AUDIO_SELECTOR,
        "outtmpl": str(folder / "audio_source.%(ext)s"),
        # Les sous-titres arrivent dans le même appel : pas de requête en plus.
        "writesubtitles": False,
        "writeautomaticsub": False,
    }

    try:
        with yt_dlp.YoutubeDL(options) as handle:
            info = handle.extract_info(url, download=True)
    except Exception as error:
        raise IngestError(_friendly_download_error(str(error))) from error

    if info.get("_type") == "playlist":
        entries = [entry for entry in (info.get("entries") or []) if entry]
        info = entries[0] if entries else info

    produced = [item for item in folder.glob("audio_source.*") if item.suffix.lower() != ".part"]
    if not produced:
        raise IngestError("La bande son n'a pas pu être récupérée.")

    return {
        "audio_file": produced[0].name,
        "info": info,
        "title": str(info.get("title") or "")[:200],
        "uploader": str(info.get("uploader") or info.get("channel") or "")[:120],
        "webpage_url": str(info.get("webpage_url") or url),
        "extractor": str(info.get("extractor_key") or ""),
        "duration": float(info.get("duration") or 0.0),
        "width": int(info.get("width") or 0),
        "height": int(info.get("height") or 0),
        "fps": float(info.get("fps") or 30.0),
        "thumbnail": str(info.get("thumbnail") or ""),
    }


def download_thumbnail(url: str, target: Path) -> bool:
    """Vignette de la plateforme : évite d'attendre la vidéo pour l'afficher."""
    if not url:
        return False
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read()
    except (urllib.error.URLError, OSError):
        return False
    if len(data) < 500:
        return False
    raw = target.with_suffix(".source")
    raw.write_bytes(data)
    # La vignette arrive parfois en WebP : FFmpeg la convertit en JPEG.
    result = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw),
         "-vf", "scale=640:-2", str(target)],
        capture_output=True,
        creationflags=NO_WINDOW,
    )
    raw.unlink(missing_ok=True)
    return result.returncode == 0 and target.exists()


def download(
    url: str,
    folder: Path,
    progress: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Télécharge la vidéo du lien dans `folder/source.*` et rend ses infos."""
    if not ytdlp_available():
        raise IngestError(
            "yt-dlp n'est pas installé. Installez-le avec : python -m pip install yt-dlp"
        )
    import yt_dlp

    folder.mkdir(parents=True, exist_ok=True)
    for stale in folder.glob("source.*"):
        stale.unlink(missing_ok=True)

    # Une vidéo YouTube arrive en deux flux séparés, image puis son : yt-dlp
    # appelle donc le compteur deux fois de zéro. On additionne les octets de
    # tous les flux pour que la barre n'avance qu'une fois, de bout en bout.
    streams: dict[str, tuple[float, float]] = {}

    def hook(status: dict[str, Any]) -> None:
        if progress is None:
            return
        if status.get("status") == "downloading":
            key = str(status.get("filename") or status.get("tmpfilename") or "flux")
            total = float(status.get("total_bytes") or status.get("total_bytes_estimate") or 0)
            streams[key] = (float(status.get("downloaded_bytes") or 0), total)
            done = sum(value[0] for value in streams.values())
            expected = sum(value[1] for value in streams.values())
            if expected:
                ratio = done / expected
                label = f"Téléchargement… {ratio:.0%} · {_size(done)} sur {_size(expected)}"
            else:
                ratio = 0.0
                label = f"Téléchargement… {_size(done)}"
            progress(min(0.88, ratio * 0.88), label)
        elif status.get("status") == "finished":
            progress(0.9, "Assemblage de la vidéo et du son…")

    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "noprogress": True,
        "format": FORMAT_SELECTOR,
        "merge_output_format": "mp4",
        "outtmpl": str(folder / "source.%(ext)s"),
        "progress_hooks": [hook],
        "retries": 3,
        "fragment_retries": 3,
        "concurrent_fragment_downloads": 4,
        "ffmpeg_location": str(Path(FFMPEG).parent) if Path(FFMPEG).is_file() else None,
    }
    options = {key: value for key, value in options.items() if value is not None}

    try:
        with yt_dlp.YoutubeDL(options) as handle:
            info = handle.extract_info(url, download=True)
    except Exception as error:
        raise IngestError(_friendly_download_error(str(error))) from error

    if info.get("_type") == "playlist":
        entries = [entry for entry in (info.get("entries") or []) if entry]
        info = entries[0] if entries else info

    produced = sorted(folder.glob("source.*"), key=lambda item: item.stat().st_size, reverse=True)
    produced = [item for item in produced if item.suffix.lower() != ".part"]
    if not produced:
        raise IngestError("Le fichier téléchargé est introuvable.")

    return {
        "source_file": produced[0].name,
        "title": str(info.get("title") or "")[:200],
        "uploader": str(info.get("uploader") or info.get("channel") or "")[:120],
        "webpage_url": str(info.get("webpage_url") or url),
        "extractor": str(info.get("extractor_key") or ""),
    }


# ---------------------------------------------------------------------------
# Recalage du transcript
# ---------------------------------------------------------------------------


def slice_cues(
    cues: list[dict[str, Any]],
    start: float,
    end: float,
    min_overlap: float = 0.5,
) -> list[dict[str, Any]]:
    """Reprend les sous-titres d'un passage, ramenés au temps du clip.

    Un sous-titre n'est gardé que si la majeure partie de sa durée tombe dans le
    passage, puis ses bornes — et les minutages de chaque mot — sont décalées de
    `start` pour que le clip démarre à zéro.
    """
    span = max(0.01, end - start)
    result: list[dict[str, Any]] = []

    for cue in cues:
        cue_start = float(cue.get("start") or 0.0)
        cue_end = max(cue_start + 0.05, float(cue.get("end") or cue_start + 1.0))
        shared = min(cue_end, end) - max(cue_start, start)
        if shared <= 0:
            continue
        if shared / (cue_end - cue_start) < min_overlap:
            continue

        new_start = max(0.0, cue_start - start)
        new_end = min(span, cue_end - start)
        if new_end - new_start < 0.1:
            continue

        shifted: dict[str, Any] = {
            "id": f"c{uuid.uuid4().hex[:9]}",
            "start": round(new_start, 3),
            "end": round(new_end, 3),
            "text": str(cue.get("text") or ""),
        }

        words = cue.get("words") or []
        if words:
            kept = []
            for word in words:
                try:
                    word_start = float(word["start"]) - start
                    word_end = float(word["end"]) - start
                except (KeyError, TypeError, ValueError):
                    kept = []
                    break
                kept.append(
                    {
                        "text": str(word.get("text") or ""),
                        "start": round(max(new_start, min(new_end, word_start)), 3),
                        "end": round(max(new_start, min(new_end, word_end)), 3),
                    }
                )
            # Le surlignage mot à mot n'est conservé que s'il reste complet :
            # un mot manquant désaligne toute la ligne.
            if kept and len(kept) == len(words):
                shifted["words"] = kept

        result.append(shifted)

    return result


# ---------------------------------------------------------------------------
# Découpe
# ---------------------------------------------------------------------------


def cut_clip(
    source: Path,
    target: Path,
    start: float,
    end: float,
    reframe_spec: dict[str, Any],
    has_audio: bool = True,
    progress: Callable[[float], None] | None = None,
    subtitled: Path | None = None,
    ass_name: str = "subtitles.ass",
    cwd: Path | None = None,
) -> None:
    """Extrait un passage recadré au format vertical.

    Quand `subtitled` est donné, **deux fichiers sortent du même appel** :

    * `target` — le clip recadré sans sous-titres, qui reste la source éditable
      du projet Cadence ;
    * `subtitled` — le Short fini, sous-titres incrustés, directement regardable
      et publiable.

    Les deux partagent le décodage et le recadrage, qui ne sont faits qu'une
    fois : seul l'encodage est doublé. `ass_name` et les polices sont lus en
    chemin relatif depuis `cwd`, pour éviter l'échappement des chemins Windows
    dans le filtre `ass`, qui prend les deux-points pour un séparateur.
    """
    duration = max(0.2, end - start)
    chain = reframe_spec.get("filter") or ""
    is_complex = bool(reframe_spec.get("complex"))

    command = [
        FFMPEG,
        "-hide_banner",
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-progress", "pipe:1",
        "-stats_period", "0.4",
        # `-ss` et `-t` sont tous deux placés **avant** `-i`, donc appliqués à
        # l'entrée : FFmpeg saute directement au bon endroit et cesse de lire au
        # bout de la durée voulue. Après `-i`, `-t` ne vaudrait que pour la
        # première sortie — la seconde encoderait la vidéo jusqu'à sa fin.
        # Les horodatages repartent de zéro, ce dont dépend l'expression de
        # suivi du recadrage, qui raisonne en temps de clip.
        "-ss",
        f"{max(0.0, start):.3f}",
        "-t",
        f"{duration:.3f}",
        "-i",
        str(source),
    ]

    burn = f"ass={ass_name}:fontsdir=fonts"

    if subtitled is not None:
        # Le flux recadré est dédoublé : une branche nue, une branche sous-titrée.
        head = chain if is_complex else (f"[0:v]{chain}" if chain else "[0:v]null")
        head = head if is_complex else head + "[v]"
        command += [
            "-filter_complex",
            f"{head};[v]split=2[clean][sub];[sub]{burn}[final]",
        ]
    elif is_complex and chain:
        # Le graphe nomme sa sortie `[v]` : on la mappe explicitement, sinon
        # FFmpeg ne sait pas quoi faire de la piste audio restée de côté.
        command += ["-filter_complex", chain]

    def outputs(label: str, destination: Path) -> list[str]:
        part = ["-map", label]
        if has_audio:
            part += ["-map", "0:a:0?"]
        # Ces fichiers sont vus tels quels : on garde une qualité large (CRF 18)
        # tout en visant le preset le plus rapide de l'encodeur.
        part += [*encoder.args("fast", crf=18), "-r", "30", "-movflags", "+faststart"]
        part += ["-c:a", "aac", "-b:a", "192k", "-ac", "2"] if has_audio else ["-an"]
        return part + ["-sn", "-dn", str(destination)]

    if subtitled is not None:
        command += outputs("[clean]", target)
        command += outputs("[final]", subtitled)
    elif is_complex and chain:
        command += outputs("[v]", target)
    else:
        if chain:
            command += ["-vf", chain]
        command += outputs("0:v:0", target)

    # Les deux flux sont fusionnés et lus au fil de l'eau. Avec un tube d'erreur
    # séparé qu'on ne lirait qu'à la fin, libass — bavard sur les polices —
    # remplit le tampon du système et FFmpeg se bloque définitivement.
    process = subprocess.Popen(
        command,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=NO_WINDOW,
    )
    assert process.stdout is not None
    noise: list[str] = []
    for line in process.stdout:
        line = line.strip()
        if line.startswith(("out_time_us=", "out_time_ms=")):
            if progress is None:
                continue
            try:
                seconds = int(line.split("=", 1)[1]) / 1_000_000
            except (ValueError, IndexError):
                continue
            progress(min(1.0, seconds / duration))
        elif line and "=" not in line.split(" ", 1)[0]:
            # Ni une ligne de `-progress` (clé=valeur), ni du vide : un message.
            noise.append(line)
            del noise[:-12]

    produced = cwd / target if cwd and not target.is_absolute() else target
    if process.wait() != 0 or not produced.exists() or produced.stat().st_size == 0:
        produced.unlink(missing_ok=True)
        raise RuntimeError(noise[-1] if noise else "FFmpeg n'a pas pu découper ce passage.")
