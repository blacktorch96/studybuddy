"""Sprachausgabe via Piper TTS (lokal, ONNX, Python-3.13-kompatibel)."""

import io
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

from study_buddy.output import console

_CACHE_DIR = Path.home() / ".cache" / "studybuddy" / "piper"
DEFAULT_VOICE = "de_DE-thorsten-medium"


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
        """Text synthetisieren und blockierend über Standard-Audioausgabe abspielen."""
        stripped = text.strip()
        if not stripped:
            return
        wav_io = io.BytesIO()
        with wave.open(wav_io, "wb") as wf:
            self._voice.synthesize(stripped, wf)
        wav_io.seek(0)
        with wave.open(wav_io, "r") as wf:
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        sd.play(audio, samplerate=sr)
        sd.wait()

    @property
    def voice_name(self) -> str:
        """Name der aktuell geladenen Stimme."""
        return self._voice_name


def _ensure_voice(voice_name: str) -> Path:
    """Stimmdatei aus Cache laden oder via piper.download herunterladen."""
    from piper.download import ensure_voice_exists, find_voice, get_voices

    try:
        model_path, _ = find_voice(voice_name, [_CACHE_DIR])
        return model_path
    except ValueError:
        pass

    console.print(f"[dim]Stimme '{voice_name}' nicht im Cache — lade herunter...[/dim]")
    voices_info = get_voices(_CACHE_DIR, update_voices=True)
    ensure_voice_exists(voice_name, [_CACHE_DIR], _CACHE_DIR, voices_info)
    model_path, _ = find_voice(voice_name, [_CACHE_DIR])
    return model_path


def list_voices(lang_prefix: str = "de_DE") -> list[str]:
    """Verfügbare Piper-Stimmen auflisten (gefiltert nach lang_prefix).

    Erfordert beim ersten Aufruf eine Internetverbindung zum Abruf der Stimmliste.
    """
    from piper.download import get_voices

    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    voices_info = get_voices(_CACHE_DIR, update_voices=True)
    names = sorted(k for k in voices_info if k.startswith(lang_prefix))
    return names if names else sorted(voices_info.keys())
