"""Détection des moments viraux dans une vidéo longue.

Deux moteurs, comme décidé à la conception :

* **heuristique local** — toujours disponible, rien ne sort de la machine. Il note
  chaque passage candidat sur les quatre axes qu'OpusClip affiche (hook, flow,
  value, trend) à partir du transcript mot à mot de Whisper et de l'enveloppe
  d'énergie de la piste audio ;
* **affinage par Claude** — optionnel, déclenché par l'utilisateur. Il renote les
  passages déjà trouvés et réécrit titres, descriptions et hashtags. Seul le
  texte du transcript est envoyé, jamais la vidéo.

Le module ne connaît ni Flask ni le modèle de projet de Cadence : il reçoit des
cues et rend des dictionnaires.
"""

from __future__ import annotations

import json
import math
import os
import re
import unicodedata
import wave
from pathlib import Path
from typing import Any, Iterable

import config

# ---------------------------------------------------------------------------
# Durées cibles — les mêmes paliers que propose OpusClip
# ---------------------------------------------------------------------------

PRESETS: dict[str, tuple[float, float]] = {
    "auto": (16.0, 75.0),
    "short": (10.0, 30.0),
    "medium": (30.0, 60.0),
    "long": (60.0, 90.0),
    "xlong": (90.0, 180.0),
}

PRESET_LABELS = {
    "auto": "Automatique",
    "short": "Moins de 30 s",
    "medium": "30 à 60 s",
    "long": "60 à 90 s",
    "xlong": "Plus de 90 s",
}

# Un clip doit rester autonome : on ne coupe jamais au milieu d'une phrase, et on
# s'autorise un tout petit décalage pour ne pas rogner le premier mot.
PRE_ROLL = 0.22
POST_ROLL = 0.32

MAX_CANDIDATES = 24000

# ---------------------------------------------------------------------------
# Lexiques
# ---------------------------------------------------------------------------

STOPWORDS = set(
    """
le la les un une des de du d l a à au aux et ou mais donc or ni car que qu qui quoi dont
où ce cet cette ces mon ton son ma ta sa mes tes ses notre votre nos vos leur leurs nous
vous ils elles il elle je j tu on se s me te lui y en est sont suis es êtes sommes était
étaient été être avoir ai as ont avons avez avait avaient eu pour par avec sans sur sous
dans entre vers chez depuis pendant pas ne plus moins très trop si comme quand alors
aussi encore déjà bien tout tous toute toutes même autre autres fait faire dit dire va
vais vas allons allez cela ça ceci celui celle ceux là ici oui non puis aussi the and you
your that this with for are was have has will what when from they their there here just
    """.split()
)

# Remplissages : beaucoup de « euh » ou de « du coup » cassent le rythme.
FILLERS = (
    "euh",
    "heu",
    "hein",
    "bah",
    "ben",
    "voilà",
    "en fait",
    "du coup",
    "genre",
    "tu vois",
    "vous voyez",
    "c'est-à-dire",
    "disons",
    "enfin bref",
    "machin",
    "truc",
    "you know",
    "like i said",
    "um",
    "uh",
)

# Ouvertures qui accrochent dans les trois premières secondes.
HOOK_PATTERNS: tuple[tuple[str, float], ...] = (
    # Questions directes au spectateur
    (r"^(pourquoi|comment|qui|quand|combien|lequel|laquelle|est-ce que|savez-vous|sais-tu|tu sais|vous savez)\b", 26.0),
    (r"^(why|how|what if|did you know|do you know)\b", 24.0),
    # Impératif, injonction
    (r"^(arrête|arrêtez|regarde|regardez|écoute|écoutez|imagine|imaginez|attends|attendez|note|notez|retiens|retenez|oublie|oubliez)\b", 24.0),
    (r"^(stop|listen|look|imagine|wait|remember|forget)\b", 20.0),
    # Négation universelle, promesse de révélation
    (r"^(personne|aucun|jamais|rien)\b", 22.0),
    (r"^(la plupart des gens|90 ?% des gens|tout le monde croit|on t'a menti|on vous a menti|on nous a menti)\b", 28.0),
    (r"^(nobody|no one|most people|everybody thinks)\b", 22.0),
    # Annonce chiffrée
    (r"^(il y a |voici |voilà )?\d+\s+(choses?|raisons?|erreurs?|étapes?|secrets?|règles?|façons?|manières?|conseils?)\b", 30.0),
    (r"^\d+\s+(things?|reasons?|mistakes?|steps?|secrets?|rules?|ways?)\b", 26.0),
    # Révélation, confidence
    (r"^(le (vrai |seul )?(problème|secret|truc|souci)|la (vraie |seule )?(raison|vérité|clé)|ce que personne)\b", 26.0),
    (r"^(j'ai|je vais te|je vais vous|je te|je vous)\s+\w+", 14.0),
    (r"^(si tu|si vous|quand tu|quand vous)\b", 18.0),
    # Contraste
    (r"^(mais |pourtant |sauf que |le problème c'est)\b", 10.0),
)

# Ouvertures molles : le passage démarre au milieu d'une idée.
WEAK_OPENERS = (
    r"^(donc|alors|et puis|et donc|du coup|ensuite|après|bref|voilà|bon|ouais|ok|d'accord|enfin)\b",
    r"^(so|then|anyway|ok|okay|yeah|right)\b",
    r"^(il|elle|ils|elles|ça|cela|ce|c'|celui|celle)\s",
)

# Thèmes qui portent sur les formats courts. La note « trend » est locale : elle
# mesure l'appétence du sujet, pas une tendance temps réel.
TREND_LEXICON: dict[str, float] = {
    # argent, travail
    "argent": 3.0, "euros": 2.0, "salaire": 2.5, "riche": 2.5, "pauvre": 2.0,
    "business": 2.5, "entreprise": 1.5, "vendre": 2.0, "client": 1.5,
    "investir": 2.5, "revenu": 2.5, "gratuit": 2.5, "cher": 1.5, "prix": 1.2,
    "money": 2.5, "rich": 2.0, "free": 2.0, "sell": 1.8,
    # erreur, risque, peur
    "erreur": 3.0, "piège": 3.0, "danger": 2.5, "risque": 2.0, "faute": 2.0,
    "échec": 2.5, "peur": 2.5, "honte": 2.0, "arnaque": 3.0, "mensonge": 3.0,
    "problème": 1.8, "mistake": 2.5, "trap": 2.5, "fear": 2.0, "scam": 3.0,
    # secret, révélation
    "secret": 3.0, "vérité": 2.8, "personne": 1.8, "caché": 2.5, "révèle": 2.5,
    "découvert": 2.0, "truth": 2.5, "dévoile": 2.2,
    # progression, méthode
    "méthode": 2.2, "astuce": 2.5, "technique": 2.0, "règle": 2.0, "étape": 1.8,
    "rapidement": 2.0, "facilement": 2.0, "simple": 1.5, "efficace": 2.0,
    "résultat": 2.0, "progrès": 2.0, "réussir": 2.5, "réussite": 2.5,
    "habitude": 2.2, "discipline": 2.2, "productivité": 2.0, "objectif": 1.8,
    # santé, corps, sommeil
    "santé": 2.5, "sommeil": 2.5, "dormir": 2.2, "fatigue": 2.0, "stress": 2.5,
    "sport": 2.0, "muscle": 2.0, "maigrir": 3.0, "manger": 1.8, "cerveau": 2.5,
    "énergie": 2.0, "douleur": 2.0, "health": 2.0, "sleep": 2.0, "brain": 2.2,
    # relations, émotions
    "amour": 2.5, "couple": 2.2, "famille": 1.8, "ami": 1.5, "confiance": 2.2,
    "respect": 1.8, "solitude": 2.0, "jalousie": 2.2, "colère": 2.0,
    "bonheur": 2.2, "motivation": 2.2, "courage": 2.0, "rêve": 2.0,
    # technologie
    "intelligence": 2.0, "ia": 2.5, "robot": 2.0, "algorithme": 2.2,
    "internet": 1.5, "réseaux": 2.0, "tiktok": 2.2, "youtube": 2.0,
    "téléphone": 1.8, "écran": 2.0, "chatgpt": 2.5,
    # spiritualité
    "dieu": 2.5, "foi": 2.2, "prière": 2.0, "esprit": 1.8, "âme": 2.0,
    "destin": 2.0, "sens": 1.5,
}

# Marqueurs de valeur : le passage apporte une information, pas du bavardage.
VALUE_MARKERS = (
    r"\bparce que\b", r"\bc'est pour ça\b", r"\bla raison\b", r"\bvoici\b",
    r"\bpremièrement\b", r"\bdeuxièmement\b", r"\bd'abord\b", r"\bensuite\b",
    r"\bpar exemple\b", r"\bconcrètement\b", r"\bautrement dit\b",
    r"\ben réalité\b", r"\bil faut\b", r"\bil suffit\b", r"\bla clé\b",
    r"\bl'astuce\b", r"\bce qui veut dire\b", r"\bdonc si\b",
    r"\bbecause\b", r"\bfor example\b", r"\bthe key\b", r"\bthat means\b",
    r"\d+\s?%", r"\b\d{2,}\b",
)

ADDRESS_WORDS = ("tu", "te", "toi", "ton", "ta", "tes", "vous", "votre", "vos", "you", "your")


# ---------------------------------------------------------------------------
# Outils texte
# ---------------------------------------------------------------------------


def _fold(text: str) -> str:
    """Minuscule sans accents, pour comparer des mots sans se soucier de la casse."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _tokens(text: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ'’-]+", text.lower())


def _band(value: float, low: float, best_low: float, best_high: float, high: float) -> float:
    """Rend 1.0 au cœur de la bande [best_low, best_high], 0 hors de [low, high]."""
    if value <= low or value >= high:
        return 0.0
    if best_low <= value <= best_high:
        return 1.0
    if value < best_low:
        return (value - low) / max(1e-6, best_low - low)
    return (high - value) / max(1e-6, high - best_high)


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


# ---------------------------------------------------------------------------
# Enveloppe audio
# ---------------------------------------------------------------------------


def audio_envelope(wav_path: Path, step: float = 0.12) -> tuple[float, list[float]]:
    """Énergie RMS de la piste audio, une valeur tous les `step` secondes.

    `audio.wav` est déjà produit par Cadence en mono 16 kHz PCM 16 bits, donc le
    module `wave` suffit — pas de décodage supplémentaire. Les valeurs sont
    normalisées sur le 95e centile pour qu'une voix forte ne sature pas tout.
    """
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy arrive avec faster-whisper
        return step, []

    try:
        with wave.open(str(wav_path), "rb") as handle:
            rate = handle.getframerate() or 16000
            channels = handle.getnchannels() or 1
            frames = handle.readframes(handle.getnframes())
    except (OSError, wave.Error):
        return step, []

    if not frames:
        return step, []

    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)

    block = max(1, int(rate * step))
    usable = (len(samples) // block) * block
    if usable < block:
        return step, []
    blocks = samples[:usable].reshape(-1, block)
    rms = np.sqrt(np.mean(np.square(blocks / 32768.0), axis=1))
    ceiling = float(np.percentile(rms, 95)) or 1.0
    return step, (rms / ceiling).clip(0.0, 1.0).round(4).tolist()


def _energy(envelope: list[float], step: float, start: float, end: float) -> float:
    """Énergie moyenne sur un intervalle, 0.5 par défaut si l'audio manque."""
    if not envelope or end <= start:
        return 0.5
    first = max(0, int(start / step))
    last = min(len(envelope), max(first + 1, int(math.ceil(end / step))))
    if first >= len(envelope):
        return 0.5
    window = envelope[first:last]
    return sum(window) / len(window) if window else 0.5


def _quietest(envelope: list[float], step: float, target: float, radius: float) -> float:
    """Instant le plus silencieux autour de `target` : on y coupe sans heurt."""
    if not envelope or radius <= 0:
        return target
    first = max(0, int((target - radius) / step))
    last = min(len(envelope), int((target + radius) / step) + 1)
    if last <= first:
        return target
    index = min(range(first, last), key=lambda i: envelope[i])
    return round(index * step, 3)


# ---------------------------------------------------------------------------
# Du transcript aux phrases
# ---------------------------------------------------------------------------

SENTENCE_END = re.compile(r"[.!?…]['\"»)\]]*\s*$")


def sentences_from_cues(cues: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Regroupe les sous-titres en phrases, l'unité de découpe d'un clip.

    Un clip qui démarre au milieu d'une phrase sonne faux : toutes les bornes
    candidates sont donc des frontières de phrase. On ferme une phrase sur une
    ponctuation finale, sur un silence de plus de 0,7 s, ou au bout de 14 s.
    """
    ordered = sorted(
        (cue for cue in cues if str(cue.get("text") or "").strip()),
        key=lambda cue: float(cue.get("start") or 0.0),
    )
    sentences: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    previous_end = 0.0

    for cue in ordered:
        start = float(cue.get("start") or 0.0)
        end = max(start + 0.1, float(cue.get("end") or start + 1.0))
        text = re.sub(r"\s+", " ", str(cue.get("text") or "")).strip()
        gap = start - previous_end

        if current is not None and (gap > 0.7 or end - current["start"] > 14.0):
            sentences.append(current)
            current = None

        if current is None:
            current = {"start": start, "end": end, "text": text, "gap_before": max(0.0, gap)}
        else:
            current["end"] = end
            current["text"] = f"{current['text']} {text}".strip()

        previous_end = end
        if SENTENCE_END.search(text):
            sentences.append(current)
            current = None

    if current is not None:
        sentences.append(current)

    for sentence in sentences:
        sentence["words"] = len(_tokens(sentence["text"]))
    return [s for s in sentences if s["words"] > 0]


# ---------------------------------------------------------------------------
# Notation
# ---------------------------------------------------------------------------


def _hook_score(text: str, energy_head: float) -> float:
    """Qualité de l'accroche : ce que le spectateur entend en trois secondes."""
    head = re.sub(r"\s+", " ", text[:220]).strip()
    folded = _fold(head)
    score = 30.0

    matched = 0.0
    for pattern, bonus in HOOK_PATTERNS:
        if re.search(pattern, folded):
            matched = max(matched, bonus)
    score += matched

    for pattern in WEAK_OPENERS:
        if re.search(pattern, folded):
            score -= 14.0
            break

    if "?" in head:
        score += 8.0
    if re.search(r"\b\d+\b", head):
        score += 6.0
    if re.search(r"\b(jamais|toujours|tout|rien|personne|meilleur|pire|plus grand|incroyable|fou|dingue)\b", folded):
        score += 7.0

    words = _tokens(head)
    if words:
        address = sum(1 for word in words if word in ADDRESS_WORDS) / len(words)
        score += min(10.0, address * 60.0)

    # Une accroche prononcée mollement passe moins bien qu'une accroche portée.
    score += (energy_head - 0.5) * 24.0
    return _clamp(score)


def _flow_score(
    sentences: list[dict[str, Any]],
    duration: float,
    target: tuple[float, float],
    ends_clean: bool,
    envelope: list[float],
    step: float,
    start: float,
    end: float,
) -> float:
    """Rythme : débit de parole, silences, et fin qui retombe bien."""
    words = sum(sentence["words"] for sentence in sentences)
    if duration <= 0 or words == 0:
        return 0.0

    # Débit confortable en français : 2,3 à 3,6 mots par seconde.
    wps = words / duration
    score = 24.0 + 42.0 * _band(wps, 0.9, 2.3, 3.6, 5.2)

    # Les silences internes : un peu de respiration oui, des trous non.
    gaps = [s["gap_before"] for s in sentences[1:]]
    long_gaps = sum(1 for gap in gaps if gap > 1.2)
    score -= min(16.0, long_gaps * 5.0)
    if gaps:
        score -= min(10.0, (sum(gaps) / duration) * 40.0)

    # Une durée au cœur du palier demandé se monte mieux qu'une durée limite.
    low, high = target
    middle = (low + high) / 2
    score += 10.0 * (1.0 - min(1.0, abs(duration - middle) / max(1.0, high - low)))

    if ends_clean:
        score += 10.0
    else:
        score -= 8.0

    # Une fin sur un silence franc évite la coupe brutale.
    tail = _energy(envelope, step, max(start, end - 0.5), end)
    if tail < 0.35:
        score += 5.0

    # Variation d'énergie : un passage monocorde endort.
    if envelope:
        first = max(0, int(start / step))
        last = min(len(envelope), int(end / step) + 1)
        window = envelope[first:last]
        if len(window) > 4:
            mean = sum(window) / len(window)
            spread = sum(abs(value - mean) for value in window) / len(window)
            score += min(9.0, spread * 36.0)

    return _clamp(score)


def _value_score(text: str, duration: float) -> float:
    """Densité d'information : du contenu, pas du remplissage."""
    words = _tokens(text)
    if not words or duration <= 0:
        return 0.0

    content = [word for word in words if word not in STOPWORDS and len(word) > 2]
    score = 20.0

    # Mots porteurs par seconde.
    score += 34.0 * _band(len(content) / duration, 0.2, 0.95, 2.1, 3.4)

    # Diversité lexicale : une idée qui tourne en rond répète les mêmes mots.
    if content:
        score += 18.0 * _band(len(set(content)) / len(content), 0.25, 0.62, 0.95, 1.01)

    folded = _fold(text)
    markers = sum(1 for pattern in VALUE_MARKERS if re.search(pattern, folded))
    score += min(18.0, markers * 4.5)

    fillers = sum(folded.count(_fold(filler)) for filler in FILLERS)
    score -= min(20.0, (fillers / max(1.0, duration / 10.0)) * 6.0)

    return _clamp(score)


def _trend_score(text: str, duration: float, keywords: list[str]) -> float:
    """Appétence du sujet : thèmes porteurs, adresse directe, enjeu."""
    words = _tokens(text)
    if not words:
        return 0.0
    folded_words = [_fold(word) for word in words]

    # Les mots du lexique sont comparés sur leur racine, pour attraper les
    # pluriels et les conjugaisons (« erreur »/« erreurs », « réussir »/
    # « réussissent ») — mais jamais sur moins de quatre lettres, sinon « ia »
    # attraperait « iatrogène » et « foi » attraperait « foire ».
    weight = 0.0
    seen: set[str] = set()
    for word in folded_words:
        for key, value in TREND_LEXICON.items():
            if key in seen:
                continue
            root = _fold(key)
            matched = word == root if len(root) < 4 else word.startswith(root[:5])
            if matched:
                weight += value
                seen.add(key)
                break

    score = 22.0 + min(42.0, weight * 3.4)

    address = sum(1 for word in folded_words if word in ADDRESS_WORDS) / len(words)
    score += min(14.0, address * 90.0)

    if "?" in text:
        score += 5.0

    # Les mots-clés demandés par l'utilisateur pèsent lourd : c'est son angle.
    if keywords:
        folded_text = _fold(text)
        hits = sum(1 for keyword in keywords if keyword and keyword in folded_text)
        if hits:
            score += min(26.0, hits * 13.0)
        else:
            score -= 18.0

    return _clamp(score)


WEIGHTS = {"hook": 0.36, "flow": 0.24, "value": 0.20, "trend": 0.20}


def _overall(parts: dict[str, float]) -> int:
    total = sum(parts[key] * weight for key, weight in WEIGHTS.items())
    return int(round(_clamp(total, 1.0, 99.0)))


# ---------------------------------------------------------------------------
# Génération des candidats
# ---------------------------------------------------------------------------


def _overlap(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Part de recouvrement, rapportée au plus court des deux passages."""
    shared = min(a["end"], b["end"]) - max(a["start"], b["start"])
    if shared <= 0:
        return 0.0
    shortest = min(a["end"] - a["start"], b["end"] - b["start"])
    return shared / shortest if shortest > 0 else 0.0


def detect_moments(
    cues: list[dict[str, Any]],
    duration: float,
    preset: str = "auto",
    limit: int = 8,
    wav_path: Path | None = None,
    keywords: str = "",
) -> list[dict[str, Any]]:
    """Trouve les meilleurs passages d'une vidéo et les note de 1 à 99.

    Toutes les fenêtres qui commencent et finissent sur une frontière de phrase
    et qui tiennent dans le palier de durée demandé sont notées, puis on garde
    les meilleures sans qu'elles se chevauchent (suppression des non-maxima).
    """
    low, high = PRESETS.get(preset) or PRESETS["auto"]
    sentences = sentences_from_cues(cues)
    if not sentences:
        return []

    step, envelope = (0.12, [])
    if wav_path is not None and Path(wav_path).exists():
        step, envelope = audio_envelope(Path(wav_path))

    keyword_list = [_fold(part) for part in re.split(r"[,\s]+", keywords or "") if len(part) > 2]

    candidates: list[dict[str, Any]] = []
    count = len(sentences)
    for first in range(count):
        start = sentences[first]["start"]
        for last in range(first, count):
            end = sentences[last]["end"]
            span = end - start
            if span > high:
                break
            if span < low:
                continue

            window = sentences[first : last + 1]
            text = " ".join(sentence["text"] for sentence in window).strip()
            head_energy = _energy(envelope, step, start, min(end, start + 3.0))
            ends_clean = bool(SENTENCE_END.search(window[-1]["text"]))

            parts = {
                "hook": _hook_score(text, head_energy),
                "flow": _flow_score(window, span, (low, high), ends_clean, envelope, step, start, end),
                "value": _value_score(text, span),
                "trend": _trend_score(text, span, keyword_list),
            }
            candidates.append(
                {
                    "start": start,
                    "end": end,
                    "duration": round(span, 2),
                    "text": text,
                    "scores": {key: int(round(value)) for key, value in parts.items()},
                    "score": _overall(parts),
                }
            )
            if len(candidates) >= MAX_CANDIDATES:
                break
        if len(candidates) >= MAX_CANDIDATES:
            break

    candidates.sort(key=lambda item: (-item["score"], item["start"]))

    kept: list[dict[str, Any]] = []
    for candidate in candidates:
        if all(_overlap(candidate, chosen) < 0.22 for chosen in kept):
            kept.append(candidate)
        if len(kept) >= max(1, limit):
            break

    kept.sort(key=lambda item: -item["score"])
    for rank, clip in enumerate(kept, start=1):
        # On élargit très légèrement vers le silence voisin : le premier mot et
        # le dernier mot ne sont jamais rognés.
        start = _quietest(envelope, step, max(0.0, clip["start"] - PRE_ROLL), 0.18)
        end = _quietest(envelope, step, min(duration or clip["end"], clip["end"] + POST_ROLL), 0.22)
        clip["start"] = round(max(0.0, min(start, clip["start"])), 3)
        clip["end"] = round(max(clip["end"], end), 3)
        if duration > 0:
            clip["end"] = round(min(clip["end"], duration), 3)
        clip["duration"] = round(clip["end"] - clip["start"], 2)
        clip["rank"] = rank
        clip["id"] = f"m{rank:02d}"
        clip["title"] = suggest_title(clip["text"])
        clip["hashtags"] = suggest_hashtags(clip["text"])
        clip["description"] = suggest_description(clip["text"], clip["hashtags"])
        clip["engine"] = "local"
        clip["selected"] = True
    return kept


# ---------------------------------------------------------------------------
# Titres, descriptions, hashtags
# ---------------------------------------------------------------------------

TITLE_MAX = 95


def _first_sentence(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?…])\s+", cleaned)
    for part in parts:
        if len(_tokens(part)) >= 4:
            return part.strip()
    return cleaned


def suggest_title(text: str) -> str:
    """Titre tiré de l'accroche réelle du passage, pas d'un gabarit aléatoire.

    Le passage le plus fort est presque toujours celui dont la première phrase
    accroche : on la reprend telle quelle, nettoyée et raccourcie.
    """
    sentence = _first_sentence(text)
    sentence = re.sub(r"^(et |mais |donc |alors |bon |ben |voilà |du coup |en fait )+", "", sentence, flags=re.I)
    sentence = sentence.strip(" ,;:-–—")
    if not sentence:
        return "Extrait"

    if len(sentence) > TITLE_MAX:
        words = sentence.split()
        trimmed: list[str] = []
        for word in words:
            if len(" ".join(trimmed + [word])) > TITLE_MAX - 1:
                break
            trimmed.append(word)
        sentence = " ".join(trimmed).rstrip(" ,;:-–—") + "…"

    sentence = sentence[0].upper() + sentence[1:]
    return sentence


def suggest_hashtags(text: str, limit: int = 6) -> list[str]:
    """Hashtags déduits des mots porteurs du passage, `#shorts` en tête."""
    words = _tokens(text)
    counts: dict[str, int] = {}
    for word in words:
        if word in STOPWORDS or len(word) < 5:
            continue
        key = _fold(word).strip("'’-")
        if not key.isalnum():
            continue
        counts[key] = counts.get(key, 0) + 1

    themes = [
        _fold(key) for key in TREND_LEXICON
        if _fold(key) in {_fold(word) for word in words}
    ]
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    tags = ["shorts"]
    for key in themes + [word for word, _ in ranked]:
        if key not in tags and len(key) >= 4:
            tags.append(key)
        if len(tags) >= limit:
            break
    return tags[:limit]


def suggest_description(text: str, hashtags: list[str]) -> str:
    """Description courte : l'accroche, puis les hashtags."""
    hook = _first_sentence(text)
    if len(hook) > 180:
        hook = hook[:177].rsplit(" ", 1)[0] + "…"
    tags = " ".join(f"#{tag}" for tag in hashtags)
    return f"{hook}\n\n{tags}".strip()


# ---------------------------------------------------------------------------
# Affinage par Claude (optionnel)
# ---------------------------------------------------------------------------

REFINE_MODEL = "claude-opus-5"

REFINE_SCHEMA = {
    "type": "object",
    "properties": {
        "clips": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "L'identifiant du passage fourni en entrée."},
                    "score": {"type": "integer", "description": "Note virale globale de 1 à 99."},
                    "hook": {"type": "integer", "description": "Force de l'accroche, 0 à 100."},
                    "flow": {"type": "integer", "description": "Rythme et cohérence, 0 à 100."},
                    "value": {"type": "integer", "description": "Valeur apportée au spectateur, 0 à 100."},
                    "trend": {"type": "integer", "description": "Appétence du sujet sur les formats courts, 0 à 100."},
                    "title": {"type": "string", "description": "Titre de Short, 95 caractères maximum, sans guillemets."},
                    "description": {"type": "string", "description": "Description YouTube, 2 à 3 lignes, hashtags à la fin."},
                    "hashtags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "4 à 8 hashtags sans le caractère #.",
                    },
                    "reason": {"type": "string", "description": "Une phrase : pourquoi ce passage marche ou non."},
                },
                "required": ["id", "score", "hook", "flow", "value", "trend", "title", "description", "hashtags", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["clips"],
    "additionalProperties": False,
}

REFINE_SYSTEM = """Tu es monteur de formats courts. Tu reçois des passages extraits \
d'une vidéo longue, déjà découpés sur des frontières de phrase, et tu dois dire \
lesquels marcheront en Short ou en Reel.

Pour chaque passage :
- note-le de 1 à 99 sur son potentiel réel, sans complaisance : un passage sans \
accroche ou qui n'a de sens qu'avec le contexte de la vidéo mérite moins de 40 ;
- note séparément l'accroche (les 3 premières secondes), le rythme, la valeur \
apportée et l'appétence du sujet ;
- écris un titre qui donne envie de cliquer sans mentir sur le contenu, dans la \
langue du passage, sans guillemets ni emoji en première position ;
- écris une description de 2 ou 3 lignes puis les hashtags ;
- dis en une phrase pourquoi ça marche ou pas.

Garde exactement les identifiants fournis. Ne réinvente pas les bornes de temps."""


class RefineUnavailable(RuntimeError):
    """Le moteur Claude n'est pas utilisable : la raison est dans le message."""


def refine_model() -> str:
    """Modèle choisi dans les réglages, celui par défaut sinon."""
    return config.load().get("refine_model") or REFINE_MODEL


def refine_available() -> dict[str, Any]:
    """Dit si l'affinage par Claude est possible, et ce qui manque sinon.

    Les deux conditions sont indépendantes : le paquet `anthropic` à jour, et
    une clé d'API. La clé vient d'abord des réglages (`data/settings.json`,
    renseigné depuis l'interface), sinon de l'environnement, sinon d'un profil
    écrit par « ant auth login ».
    """
    state: dict[str, Any] = {
        "available": False,
        "reason": "",
        "model": refine_model(),
        **config.public(),
    }
    try:
        import anthropic
    except ImportError:
        state["reason"] = (
            "Le paquet anthropic n'est pas installé. "
            "Installez-le avec : python -m pip install \"anthropic>=0.70\""
        )
        return state

    version = getattr(anthropic, "__version__", "0")
    try:
        major, minor = (int(part) for part in version.split(".")[:2])
    except ValueError:
        major, minor = 0, 0
    if major < 1 and minor < 70:
        state["reason"] = (
            f"Le paquet anthropic installé est trop ancien ({version}). "
            "Mettez-le à jour : python -m pip install -U \"anthropic>=0.70\""
        )
        return state

    key, _source = config.anthropic_key()
    if not key and not _has_cli_profile():
        state["reason"] = (
            "Aucune clé d'API. Collez-la dans le champ ci-dessous, "
            "ou connectez-vous une fois avec « ant auth login »."
        )
        return state

    state["available"] = True
    return state


def _has_cli_profile() -> bool:
    """Les SDK lisent aussi un profil écrit par « ant auth login »."""
    for base in (os.environ.get("XDG_CONFIG_HOME"), Path.home() / ".config"):
        if not base:
            continue
        if (Path(base) / "anthropic").is_dir():
            return True
    return False


def refine_with_claude(
    clips: list[dict[str, Any]],
    language: str | None = None,
    model: str | None = None,
) -> list[dict[str, Any]]:
    """Renote les passages et réécrit leurs métadonnées avec Claude.

    Seul le texte des passages part vers l'API : ni la vidéo, ni l'audio, ni le
    moindre fichier. Les bornes de temps restent celles trouvées en local.
    """
    state = refine_available()
    if not state["available"]:
        raise RefineUnavailable(state["reason"])
    if not clips:
        return []

    model = model or refine_model()

    import anthropic

    payload = [
        {
            "id": clip["id"],
            "start": round(float(clip["start"]), 1),
            "duration": round(float(clip["duration"]), 1),
            "local_score": clip.get("score"),
            "text": clip["text"],
        }
        for clip in clips
    ]
    spoken = f"La vidéo est en {language}." if language else ""

    # Sans clé explicite, le SDK retombe sur l'environnement ou sur le profil
    # écrit par « ant auth login » : c'est exactement ce qu'on veut quand le
    # champ des réglages est vide.
    key, _source = config.anthropic_key()
    client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=model,
            max_tokens=16000,
            system=REFINE_SYSTEM,
            thinking={"type": "adaptive"},
            output_config={
                "effort": "medium",
                "format": {"type": "json_schema", "schema": REFINE_SCHEMA},
            },
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"{spoken}\nVoici {len(payload)} passages à évaluer.\n\n"
                        + json.dumps(payload, ensure_ascii=False, indent=1)
                    ),
                }
            ],
        )
    except anthropic.APIStatusError as error:
        raise RefineUnavailable(f"L'API Claude a répondu {error.status_code} : {error.message}") from error
    except anthropic.APIConnectionError as error:
        raise RefineUnavailable("Impossible de joindre l'API Claude. Vérifiez la connexion.") from error

    if getattr(response, "stop_reason", "") == "refusal":
        raise RefineUnavailable("Claude a refusé d'évaluer ce contenu.")

    raw = "".join(block.text for block in response.content if block.type == "text")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RefineUnavailable("La réponse de Claude n'était pas exploitable.") from error

    by_id = {str(item.get("id")): item for item in (parsed.get("clips") or [])}
    for clip in clips:
        found = by_id.get(clip["id"])
        if not found:
            continue
        clip["scores"] = {
            key: int(_clamp(float(found.get(key, clip["scores"].get(key, 0)))))
            for key in ("hook", "flow", "value", "trend")
        }
        clip["score"] = int(_clamp(float(found.get("score", clip["score"])), 1, 99))
        title = str(found.get("title") or "").strip().strip('"')
        if title:
            clip["title"] = title[:TITLE_MAX]
        description = str(found.get("description") or "").strip()
        if description:
            clip["description"] = description[:4800]
        tags = [
            re.sub(r"[^0-9A-Za-zÀ-ÿ_]", "", str(tag)).lower()
            for tag in (found.get("hashtags") or [])
        ]
        tags = [tag for tag in tags if len(tag) >= 3][:10]
        if tags:
            clip["hashtags"] = tags
        clip["reason"] = str(found.get("reason") or "")[:400]
        clip["engine"] = "claude"

    clips.sort(key=lambda item: -item["score"])
    for rank, clip in enumerate(clips, start=1):
        clip["rank"] = rank
    return clips
