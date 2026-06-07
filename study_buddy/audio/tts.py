"""Sprachausgabe via Coqui XTTS-v2 (lokal, neural, mehrsprachig)."""

import os

import numpy as np
import sounddevice as sd

from study_buddy.output import console

_MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"
_LANGUAGE = "de"
_SAMPLE_RATE = 24_000
DEFAULT_SPEAKER = "Claribel Dervla"


class CoquiTTS:
    """Text-to-Speech via XTTS-v2.

    Beim ersten Start wird das Modell (~1.8 GB) heruntergeladen und gecacht.
    Danach läuft alles lokal ohne Internetverbindung.
    """

    def __init__(self, speaker: str = DEFAULT_SPEAKER, gpu: bool = True) -> None:
        """Modell laden. gpu=False als CPU-Fallback."""
        os.environ.setdefault("COQUI_TOS_AGREED", "1")
        from TTS.api import TTS  # noqa: PLC0415 — lazy import, TTS ist schwer

        console.print(f"[dim]Lade XTTS-v2 Modell (Sprecher: {speaker})...[/dim]")
        self._tts = TTS(_MODEL_NAME, gpu=gpu)
        self._speaker = speaker

    def speak(self, text: str) -> None:
        """Text synthetisieren und blockierend über Standard-Audioausgabe abspielen."""
        stripped = text.strip()
        if not stripped:
            return
        wav = self._tts.tts(text=stripped, speaker=self._speaker, language=_LANGUAGE)
        audio = np.array(wav, dtype=np.float32)
        sd.play(audio, samplerate=_SAMPLE_RATE)
        sd.wait()

    @property
    def speakers(self) -> list[str]:
        """Alle verfügbaren XTTS-Sprecher-Namen."""
        return list(self._tts.speakers or [])
