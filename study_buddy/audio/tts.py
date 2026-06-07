"""Sprachausgabe via Piper TTS (lokal, ONNX, Python-3.13-kompatibel)."""

import json
import re
from collections.abc import Callable
from pathlib import Path

import httpx
import numpy as np
import sounddevice as sd
from rich.progress import BarColumn, DownloadColumn, Progress, TransferSpeedColumn

from study_buddy.output import console

_CACHE_DIR = Path.home() / ".cache" / "studybuddy" / "piper"

_ABBREV: list[tuple[re.Pattern[str], str | Callable[[re.Match[str]], str]]] = [
    # Klammern entfernen, Inhalt behalten: (KLR) → KLR, (siehe oben) → siehe oben
    (re.compile(r"\(([^)]{1,80})\)"), r"\1"),
    (re.compile(r"\bd\.h\.", re.IGNORECASE), "das heißt"),
    (re.compile(r"\bz\.B\.", re.IGNORECASE), "zum Beispiel"),
    (re.compile(r"\bu\.a\.", re.IGNORECASE), "unter anderem"),
    (re.compile(r"\busw\.", re.IGNORECASE), "und so weiter"),
    (re.compile(r"\bu\.s\.w\.", re.IGNORECASE), "und so weiter"),
    (re.compile(r"\betc\.", re.IGNORECASE), "et cetera"),
    (re.compile(r"\bca\.", re.IGNORECASE), "circa"),
    (re.compile(r"\bvs\.", re.IGNORECASE), "versus"),
    (re.compile(r"\bbzw\.", re.IGNORECASE), "beziehungsweise"),
    (re.compile(r"\bggf\.", re.IGNORECASE), "gegebenenfalls"),
    (re.compile(r"\binkl\.", re.IGNORECASE), "inklusive"),
    (re.compile(r"\bexkl\.", re.IGNORECASE), "exklusive"),
    (re.compile(r"\blt\.", re.IGNORECASE), "laut"),
    (re.compile(r"\bm\.E\.", re.IGNORECASE), "meines Erachtens"),
    (re.compile(r"\bv\.a\.", re.IGNORECASE), "vor allem"),
    (re.compile(r"\bz\.T\.", re.IGNORECASE), "zum Teil"),
    (re.compile(r"\bS\.\s*(\d+)", re.IGNORECASE), r"Seite \1"),
    (re.compile(r"\bAbb\.\s*(\d+)", re.IGNORECASE), r"Abbildung \1"),
    # Großbuchstaben-Abkürzungen buchstabieren: GOB → G. O. B., FIBU → F. I. B. U.
    (re.compile(r"\b[A-ZÄÖÜ]{2,}\b"), lambda m: ". ".join(m.group(0)) + "."),
]


def _expand_abbreviations(text: str) -> str:
    """Gebräuchliche Abkürzungen für natürliche Sprachausgabe ausschreiben."""
    for pattern, replacement in _ABBREV:
        text = pattern.sub(replacement, text)
    return text
DEFAULT_VOICE = "de_DE-thorsten-medium"
_VOICES_JSON_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/voices.json?download=true"
)


class PiperTTS:
    """Text-to-Speech via Piper (ONNX, lokal).

    Beim ersten Start wird die Stimmdatei (~65 MB) heruntergeladen und gecacht.
    Danach läuft alles ohne Internetverbindung.
    """

    def __init__(self, voice_name: str = DEFAULT_VOICE) -> None:
        """Stimme laden, bei Bedarf herunterladen."""
        from piper.voice import PiperVoice

        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        model_path = _ensure_voice(voice_name)
        console.print(f"[dim]Lade Piper-Stimme '{voice_name}'...[/dim]")
        self._voice = PiperVoice.load(str(model_path))
        self._voice_name = voice_name

    def speak(self, text: str) -> None:
        """Text synthetisieren und blockierend abspielen.

        synthesize() gibt AudioChunk-Objekte zurück; audio_float_array ist float32 in [-1, 1].
        Stille-Padding verhindert Abschneiden am Anfang (Stream-Init) und Ende (Puffer-Drain).
        """
        stripped = _expand_abbreviations(text.strip())
        if not stripped:
            return
        chunks = list(self._voice.synthesize(stripped))
        if not chunks:
            return
        sample_rate = self._voice.config.sample_rate
        audio = np.concatenate([c.audio_float_array for c in chunks])
        silence_start = np.zeros(int(sample_rate * 0.30), dtype=np.float32)  # 300 ms
        silence_end = np.zeros(int(sample_rate * 0.30), dtype=np.float32)    # 300 ms
        audio = np.concatenate([silence_start, audio, silence_end])
        sd.play(audio, samplerate=sample_rate, blocksize=4096)
        sd.wait()

    @property
    def voice_name(self) -> str:
        """Name der geladenen Stimme."""
        return self._voice_name


def _ensure_voice(voice_name: str) -> Path:
    """Stimmdatei aus Cache laden, sonst herunterladen."""
    model_path = _CACHE_DIR / f"{voice_name}.onnx"
    config_path = _CACHE_DIR / f"{voice_name}.onnx.json"
    if model_path.exists() and config_path.exists():
        return model_path
    _download_voice_files(voice_name)
    return model_path


def _download_voice_files(voice_name: str) -> None:
    """Stimmdateien (.onnx + .onnx.json) via Piper-URL herunterladen."""
    from piper.download_voices import URL_FORMAT, VOICE_PATTERN

    m = VOICE_PATTERN.match(voice_name)
    if not m:
        raise RuntimeError(
            f"Ungültiger Stimm-Name '{voice_name}'. "
            "Format: '<sprache>-<name>-<qualität>', z. B. 'de_DE-thorsten-medium'"
        )
    fmt = {
        "lang_family": m.group("lang_family"),
        "lang_code": f"{m.group('lang_family')}_{m.group('lang_region')}",
        "voice_name": m.group("voice_name"),
        "voice_quality": m.group("voice_quality"),
    }
    for ext in (".onnx", ".onnx.json"):
        dest = _CACHE_DIR / f"{voice_name}{ext}"
        if not dest.exists():
            _download_file(URL_FORMAT.format(extension=ext, **fmt), dest)


def _download_file(url: str, dest: Path) -> None:
    """Datei mit Rich-Fortschrittsbalken herunterladen."""
    with Progress(BarColumn(), DownloadColumn(), TransferSpeedColumn(), console=console) as progress:
        task = progress.add_task(dest.name, total=None)
        with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("content-length", 0)) or None
            progress.update(task, total=total)
            with open(dest, "wb") as f:
                for chunk in resp.iter_bytes(chunk_size=8192):
                    f.write(chunk)
                    progress.advance(task, len(chunk))


def list_voices(lang_prefix: str = "de_DE") -> list[str]:
    """Verfügbare Piper-Stimmen abrufen und nach lang_prefix filtern.

    Erfordert beim Aufruf eine Internetverbindung.
    """
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    resp = httpx.get(_VOICES_JSON_URL, follow_redirects=True, timeout=30.0)
    resp.raise_for_status()
    voices_info = resp.json()
    names = sorted(k for k in voices_info if k.startswith(lang_prefix))
    return names if names else sorted(voices_info.keys())
