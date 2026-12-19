"""Recadrage vertical 9:16 avec suivi du sujet.

OpusClip appelle ça « ReframeAnything » : la vidéo d'origine est en 16:9, le
Short est en 9:16, et il faut décider à chaque instant quelle part de l'image on
garde. Un recadrage centré fixe coupe la tête de celui qui parle dès qu'il n'est
pas au milieu ; on suit donc le visage.

Le suivi se fait avec OpenCV (livré avec l'installation Anaconda de cette
machine) : on échantillonne quelques images par seconde, on détecte les visages,
on lisse la trajectoire, puis on la traduit en une expression FFmpeg. FFmpeg fait
le vrai travail sur toutes les images, OpenCV ne sert qu'à décider où regarder.

Si OpenCV manque ou si aucun visage n'est trouvé, on retombe sur un recadrage
centré : le rendu reste correct, seul le suivi est perdu.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Formats de sortie proposés dans l'interface.
MODES = {
    "auto": "Automatique",
    "face": "Suivi du visage",
    "center": "Recadrage centré",
    "blur": "Entier sur fond flou",
    "none": "Format d'origine",
}

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920

# Cadence d'échantillonnage du suivi : 3 images par seconde suffisent pour une
# tête qui bouge, et restent assez légères pour analyser une heure de vidéo.
SAMPLES_PER_SECOND = 3.0

# Largeur des images d'analyse. 480 est le compromis : assez fin pour qu'un
# visage de plan large fasse encore une vingtaine de pixels, assez petit pour
# que la détection coûte quelques millisecondes par image.
SAMPLE_WIDTH = 480

# Proportion de relevés où un visage est trouvé, au-dessus de laquelle on suit
# franchement la personne.
FACE_CONFIDENCE = 0.25

# Densité de lignes de texte à partir de laquelle l'image est tenue pour une
# diapositive ou un partage d'écran. Mesuré sur des cas réels : un plan large
# sur un orateur donne 0,001, une diapositive de verset 0,016 à 0,054. Un
# recadrage 9:16 y couperait le texte en plein milieu.
TEXT_DENSITY = 0.008

# Proportion de relevés où un mouvement est repérable, au-dessus de laquelle on
# considère qu'il y a bien quelqu'un à suivre, même si le visage est trop loin
# pour être détecté.
MOTION_CONFIDENCE = 0.30

# Au-delà de cette part de visages, le plan est tenu pour un gros plan sur une
# personne : un texte au mur derrière elle ne doit pas empêcher le recadrage.
FACE_DOMINANT = 0.50

# Écart de luminosité à partir duquel un pixel compte comme « en mouvement ».
MOTION_THRESHOLD = 14

# Un centre déduit du mouvement est moins sûr qu'un visage : on le ramène d'un
# tiers vers le milieu de l'image. Le cadre reste alors sur une composition
# plausible au lieu de partir sur un mur ou un bord de décor.
MOTION_PULL = 0.35

# Le cadre ne bouge que si le sujet s'éloigne de plus de 6 % de la largeur du
# centre courant : sans cette zone morte, le cadre tremble en permanence.
DEADBAND = 0.06

# Deux mouvements ne peuvent pas s'enchaîner plus vite que ça.
MIN_MOVE_INTERVAL = 0.7
MAX_KEYFRAMES = 26


def crop_box(width: int, height: int) -> tuple[int, int]:
    """Taille de la fenêtre 9:16 la plus large qui tienne dans l'image source."""
    if width <= 0 or height <= 0:
        return TARGET_WIDTH, TARGET_HEIGHT
    crop_h = min(height, int(width * 16 / 9))
    crop_w = min(width, int(round(crop_h * 9 / 16)))
    # FFmpeg et libx264 veulent des dimensions paires.
    return max(2, crop_w - crop_w % 2), max(2, crop_h - crop_h % 2)


def opencv_available() -> bool:
    try:
        import cv2  # noqa: F401
    except ImportError:
        return False
    return True


# ---------------------------------------------------------------------------
# Suivi
# ---------------------------------------------------------------------------


def _sample_frames(video: Path, start: float, span: float, width: int = SAMPLE_WIDTH):
    """Extrait des images réduites en niveaux de gris, par un seul appel FFmpeg.

    Décoder du 1080p dans OpenCV image par image coûtait plusieurs secondes par
    clip. FFmpeg sait sous-échantillonner et réduire en une passe, et nous rend
    directement des octets bruts : il n'y a plus qu'à les relire.
    """
    import numpy as np

    height = max(2, int(round(width * 9 / 16)))
    height -= height % 2
    command = [
        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-ss", f"{max(0.0, start):.3f}", "-i", str(video), "-t", f"{span:.3f}",
        "-vf", f"fps={SAMPLES_PER_SECOND},scale={width}:{height}",
        "-pix_fmt", "gray", "-f", "rawvideo", "-",
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, timeout=180, creationflags=NO_WINDOW
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0 or not result.stdout:
        return []

    frame_bytes = width * height
    count = len(result.stdout) // frame_bytes
    if count == 0:
        return []
    buffer = np.frombuffer(result.stdout[: count * frame_bytes], dtype=np.uint8)
    return list(buffer.reshape(count, height, width))


def _text_density(frames) -> float:
    """Mesure à quel point l'image ressemble à une page de texte.

    On compte les rangées de pixels où les contours verticaux sont nombreux :
    c'est la signature d'une ligne de texte. Un visage ou un décor n'en produit
    presque pas, une diapositive en produit beaucoup.
    """
    import numpy as np

    if not frames:
        return 0.0
    # Un échantillon suffit : la mesure sert à classer, pas à quantifier.
    sample = np.stack(frames[:: max(1, len(frames) // 24)]).astype(np.float32)
    edges = np.abs(np.diff(sample, axis=2)) > 30
    rows = edges.mean(axis=2)
    return float((rows > 0.12).mean())


def _motion_center(previous, frame) -> float | None:
    """Centre horizontal de ce qui bouge entre deux images, de 0 à 1.

    C'est le filet de sécurité du cadrage : sur un plan large, le détecteur de
    visages ne voit rien et un cadre centré ne montrerait qu'une scène vide.
    La personne qui parle est en général la seule chose qui bouge.
    """
    import numpy as np

    diff = np.abs(frame.astype(np.int16) - previous.astype(np.int16))
    mask = diff > MOTION_THRESHOLD
    columns = mask.sum(axis=0).astype(np.float32)
    total = float(columns.sum())
    # Trop peu de pixels : plan fixe, rien à suivre. Trop : coupe ou flash.
    span = mask.shape[0] * mask.shape[1]
    if total < span * 0.004 or total > span * 0.5:
        return None
    positions = np.arange(columns.shape[0], dtype=np.float32)
    return float((columns * positions).sum() / total) / columns.shape[0]


def track_subject(
    video: Path,
    start: float,
    end: float,
    width: int,
    height: int,
) -> tuple[list[tuple[float, float]], str, float, float, float]:
    """Suit le sujet dans un passage.

    Rend (relevés, méthode, part de visages, part de mouvement, densité de
    texte). Chaque relevé est un couple (instant du clip, centre horizontal de
    0 à 1).

    Chaque relevé est un couple (instant du clip, centre horizontal de 0 à 1).
    Le visage prime ; à défaut, on suit le mouvement ; à défaut encore, on garde
    la dernière position connue. On ne rend jamais un cadre centré par défaut
    sans le dire, parce que c'est précisément ce qui fait filmer le vide.
    """
    try:
        import cv2
    except ImportError:
        return [], "sans OpenCV", 0.0, 0.0, 0.0

    span = max(0.0, end - start)
    if span <= 0 or width <= 0:
        return [], "intervalle vide", 0.0, 0.0, 0.0

    frames = _sample_frames(video, start, span)
    if not frames:
        return [], "images illisibles", 0.0, 0.0, 0.0

    cascade = cv2.CascadeClassifier(
        str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
    )
    profile = cv2.CascadeClassifier(
        str(Path(cv2.data.haarcascades) / "haarcascade_profileface.xml")
    )
    if cascade.empty():
        return [], "détecteur absent", 0.0, 0.0, 0.0

    frame_width = frames[0].shape[1]
    samples: list[tuple[float, float]] = []
    last_center: float | None = None
    faces_found = 0
    motion_found = 0

    for index, frame in enumerate(frames):
        moment = index / SAMPLES_PER_SECOND
        equalised = cv2.equalizeHist(frame)
        found = cascade.detectMultiScale(equalised, 1.12, 4, minSize=(20, 20))
        if len(found) == 0 and not profile.empty():
            found = profile.detectMultiScale(equalised, 1.12, 4, minSize=(20, 20))

        center: float | None = None
        if len(found) > 0:
            # Le plus grand visage, avec une préférence pour celui qui reste
            # près du précédent : sur un plan à deux, le cadre ne saute pas.
            def weight(face: Any) -> float:
                x, _y, w, h = face
                area = float(w * h)
                middle = (x + w / 2) / frame_width
                if last_center is None:
                    return area
                return area * (1.0 - 0.55 * min(1.0, abs(middle - last_center) * 2.2))

            x, _y, w, _h = max(found, key=weight)
            center = (x + w / 2) / frame_width
            faces_found += 1
        elif index > 0:
            center = _motion_center(frames[index - 1], frame)
            if center is not None:
                center = center * (1.0 - MOTION_PULL) + 0.5 * MOTION_PULL
                motion_found += 1

        if center is None:
            center = last_center
        if center is None:
            continue
        last_center = center
        samples.append((moment, center))

    text = _text_density(frames)
    if not samples:
        return [], "sujet introuvable", 0.0, 0.0, text
    ratio = faces_found / len(frames)
    motion_ratio = motion_found / len(frames)
    if faces_found >= len(samples) * 0.4:
        method = f"visage suivi sur {faces_found} relevés"
    elif faces_found:
        method = f"visage sur {faces_found} relevés, mouvement sur {motion_found}"
    else:
        method = f"mouvement suivi sur {motion_found} relevés"
    return samples, method, ratio, motion_ratio, text


def _smooth(samples: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Moyenne glissante sur 1,2 s : le cadre suit la tête, pas ses tremblements."""
    window = 1.2
    smoothed: list[tuple[float, float]] = []
    for moment, _center in samples:
        nearby = [value for other, value in samples if abs(other - moment) <= window / 2]
        smoothed.append((moment, sum(nearby) / len(nearby)))
    return smoothed


def _keyframes(samples: list[tuple[float, float]], span: float) -> list[tuple[float, float]]:
    """Réduit la trajectoire lissée à quelques points de passage.

    La zone morte fait qu'un sujet qui reste à peu près en place ne produit
    aucun mouvement : le cadre se verrouille, puis panoramique quand le sujet
    sort vraiment de la zone.
    """
    if not samples:
        return []

    held = samples[0][1]
    keys: list[tuple[float, float]] = [(0.0, held)]
    last_move = 0.0
    for moment, center in samples:
        if abs(center - held) < DEADBAND:
            continue
        if moment - last_move < MIN_MOVE_INTERVAL:
            continue
        held = center
        last_move = moment
        keys.append((round(moment, 2), center))
        if len(keys) >= MAX_KEYFRAMES:
            break

    keys.append((round(span, 2), held))
    # On retire les doublons de temps que l'arrondi peut créer.
    unique: list[tuple[float, float]] = []
    for moment, center in keys:
        if unique and moment <= unique[-1][0]:
            continue
        unique.append((moment, center))
    return unique


def _x_expression(keys: list[tuple[float, float]], crop_w: int, width: int) -> str:
    """Traduit la trajectoire en expression FFmpeg pour `crop=x=…`.

    On interpole linéairement entre les points de passage, en imbriquant des
    `if(lt(t, …), …, …)`. `t` est le temps dans le clip, qui démarre à zéro
    puisque la découpe a déjà été faite.
    """
    travel = max(0, width - crop_w)
    if travel == 0 or not keys:
        return str(travel // 2)

    def position(center: float) -> float:
        """Centre du sujet → coin gauche du cadre, borné à l'image."""
        return max(0.0, min(float(travel), center * width - crop_w / 2))

    if len(keys) == 1:
        return f"{position(keys[0][1]):.1f}"

    expression = f"{position(keys[-1][1]):.1f}"
    for index in range(len(keys) - 2, -1, -1):
        t0, c0 = keys[index]
        t1, c1 = keys[index + 1]
        x0, x1 = position(c0), position(c1)
        gap = max(0.04, t1 - t0)
        if abs(x1 - x0) < 1.0:
            segment = f"{x0:.1f}"
        else:
            segment = f"({x0:.1f}+{x1 - x0:.1f}*(t-{t0:.2f})/{gap:.2f})"
        expression = f"if(lt(t,{t1:.2f}),{segment},{expression})"
    return expression


# ---------------------------------------------------------------------------
# Construction du filtre
# ---------------------------------------------------------------------------


def build_filter(
    video: Path,
    start: float,
    end: float,
    width: int,
    height: int,
    mode: str = "auto",
) -> dict[str, Any]:
    """Rend le filtre FFmpeg qui met ce passage au format vertical.

    Le résultat contient `filter` (une chaîne prête pour `-vf`), la définition
    de sortie, et un journal de ce qui a réellement été fait — l'interface
    affiche « visage suivi sur 52 relevés » ou « diapositive : image entière ».

    En mode **automatique**, la décision se prend passage par passage. Un plan
    où l'on voit un visage se recadre en suivant la personne. Un plan de
    diapositive, lui, ne se recadre pas : un cadre 9:16 y couperait le texte en
    plein milieu et le rendrait illisible. On y montre l'image entière.
    """
    if mode not in MODES:
        mode = "auto"

    if mode == "none":
        return {
            "mode": "none",
            "filter": "",
            "width": width,
            "height": height,
            "detail": "Format d'origine conservé",
            "keyframes": 0,
        }

    def whole_frame(detail: str) -> dict[str, Any]:
        """Image entière posée sur une copie d'elle-même, agrandie et floutée."""
        chain = (
            "[0:v]split=2[bg][fg];"
            f"[bg]scale={TARGET_WIDTH}:{TARGET_HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={TARGET_WIDTH}:{TARGET_HEIGHT},gblur=sigma=26[bgb];"
            f"[fg]scale={TARGET_WIDTH}:-2[fgs];"
            "[bgb][fgs]overlay=(W-w)/2:(H-h)/2[v]"
        )
        return {
            "mode": "blur",
            "filter": chain,
            "complex": True,
            "width": TARGET_WIDTH,
            "height": TARGET_HEIGHT,
            "detail": detail,
            "keyframes": 0,
        }

    if mode == "blur":
        return whole_frame("Image entière sur fond flou")

    crop_w, crop_h = crop_box(width, height)
    scale = f"scale={TARGET_WIDTH}:{TARGET_HEIGHT}:flags=lanczos"

    # Déjà vertical : rien à recadrer horizontalement.
    if crop_w >= width:
        return {
            "mode": "center",
            "filter": f"crop={crop_w}:{crop_h}:0:(ih-{crop_h})/2,{scale}",
            "width": TARGET_WIDTH,
            "height": TARGET_HEIGHT,
            "detail": "Source déjà verticale, mise à l'échelle seule",
            "keyframes": 0,
        }

    centered = f"crop={crop_w}:{crop_h}:{(width - crop_w) // 2}:(ih-{crop_h})/2,{scale}"

    if mode == "center":
        return {
            "mode": "center",
            "filter": centered,
            "width": TARGET_WIDTH,
            "height": TARGET_HEIGHT,
            "detail": "Cadre centré fixe",
            "keyframes": 0,
        }

    if not opencv_available():
        return {
            "mode": "center",
            "filter": centered,
            "width": TARGET_WIDTH,
            "height": TARGET_HEIGHT,
            "detail": "OpenCV absent : cadre centré",
            "keyframes": 0,
        }

    samples, method, faces, motion, text = track_subject(video, start, end, width, height)

    if mode == "auto":
        # Trois cas, dans cet ordre. Un visage bien présent : on le suit. Pas de
        # visage mais du texte à l'image : c'est une diapositive, la recadrer
        # couperait les mots, on montre tout. Ni l'un ni l'autre mais du
        # mouvement : c'est quelqu'un de trop loin pour être détecté, on le suit
        # quand même plutôt que de le laisser minuscule dans un cadre entier.
        # Le texte l'emporte sur le visage : perdre des mots est irréparable,
        # alors qu'une image entière est seulement moins percutante. Sauf quand
        # le visage occupe vraiment le plan — là, le texte est au décor.
        if text >= TEXT_DENSITY and faces < FACE_DOMINANT:
            return whole_frame("Image entière (texte à l'écran, recadrer couperait les mots)")
        if faces < FACE_CONFIDENCE and motion < MOTION_CONFIDENCE and not samples:
            return whole_frame(f"Image entière ({method})")

    if not samples:
        if mode == "auto":
            return whole_frame(f"Image entière ({method})")
        return {
            "mode": "center",
            "filter": centered,
            "width": TARGET_WIDTH,
            "height": TARGET_HEIGHT,
            "detail": f"Sujet non repéré ({method}) : cadre centré",
            "keyframes": 0,
        }

    span = max(0.1, end - start)
    keys = _keyframes(_smooth(samples), span)
    expression = _x_expression(keys, crop_w, width)
    moves = max(0, len(keys) - 2)
    detail = method[0].upper() + method[1:]
    detail += f", {moves} panoramique{'s' if moves > 1 else ''}" if moves else ", cadre verrouillé"
    return {
        "mode": "face",
        "filter": f"crop={crop_w}:{crop_h}:x='{expression}':y=(ih-{crop_h})/2,{scale}",
        "width": TARGET_WIDTH,
        "height": TARGET_HEIGHT,
        "detail": detail,
        "keyframes": len(keys),
    }
