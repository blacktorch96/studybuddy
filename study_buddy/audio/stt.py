"""Spracheingabe via faster-whisper und Push-to-Talk (pynput + sounddevice)."""

import threading
import time

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from pynput import keyboard as pk

from study_buddy.output import console


class FasterWhisperSTT:
    """Push-to-Talk Sprachtranskription via faster-whisper.

    Space halten → aufnehmen → loslassen → Transkript.
    Q oder Esc während des Wartens → gibt 'beenden' zurück.
    """

    SAMPLE_RATE = 16_000

    def __init__(
        self,
        model_size: str,
        device: str = "cuda",
        compute_type: str = "int8_float16",
        audio_device: str | None = None,
    ) -> None:
        """Modell laden. device='cpu', compute_type='int8' als CPU-Fallback."""
        idx, name = _find_input_device(audio_device)
        self._audio_device_idx = idx
        self.input_device_name = name
        console.print(f"[dim]Lade Whisper-Modell '{model_size}' ({device})...[/dim]")
        self._model = WhisperModel(model_size, device=device, compute_type=compute_type)

    def record_and_transcribe(self) -> str:
        """PTT-Aufnahme und Transkription in einem Schritt.

        Gibt 'beenden' zurück wenn Q oder Esc gedrückt wird.
        Gibt '' zurück wenn keine Audiodaten aufgezeichnet wurden.
        """
        pressed = threading.Event()
        released = threading.Event()
        quit_req = threading.Event()

        def on_press(key: pk.Key | pk.KeyCode) -> bool | None:
            if key == pk.Key.space:
                pressed.set()
            elif key == pk.Key.esc or (hasattr(key, "char") and key.char == "q"):
                quit_req.set()
                return False
            return None

        def on_release(key: pk.Key | pk.KeyCode) -> bool | None:
            if key == pk.Key.space and pressed.is_set():
                released.set()
                return False
            return None

        console.print("[dim]Space halten → sprechen → loslassen  |  Q/Esc = Beenden[/dim]")

        frames: list[np.ndarray] = []
        listener = pk.Listener(on_press=on_press, on_release=on_release)
        listener.start()

        try:
            while not pressed.is_set() and not quit_req.is_set():
                time.sleep(0.02)

            if quit_req.is_set():
                return "beenden"

            console.print("[red]● Aufnahme läuft...[/red]")

            with sd.InputStream(
                device=self._audio_device_idx,
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="float32",
            ) as stream:
                while not released.is_set():
                    chunk, _ = stream.read(1024)
                    frames.append(chunk.copy())
        finally:
            listener.stop()

        if not frames:
            return ""

        audio = np.concatenate(frames).flatten()
        console.print("[dim]Transkribiere...[/dim]")
        segments, _ = self._model.transcribe(audio, language="de")
        transcript = " ".join(seg.text for seg in segments).strip()
        console.print(f"[dim]>[/dim] {transcript}")
        return transcript


def _find_input_device(preference: str | None = None) -> tuple[int, str]:
    """Audio-Eingang per Name (Teilstring) oder Index-String suchen, sonst ersten nehmen.

    Nötig weil PortAudio auf Windows keinen Default-Device (-1) liefert.
    """
    devices = sd.query_devices()

    if preference is not None:
        if preference.isdigit():
            idx = int(preference)
            if 0 <= idx < len(devices) and devices[idx]["max_input_channels"] > 0:
                return idx, devices[idx]["name"]
            raise RuntimeError(f"Gerät {idx} ist kein gültiger Audio-Eingang.")
        matches = [
            (i, d["name"])
            for i, d in enumerate(devices)
            if preference.lower() in d["name"].lower() and d["max_input_channels"] > 0
        ]
        if matches:
            return matches[0]
        raise RuntimeError(f"Audio-Eingang '{preference}' nicht gefunden.")

    for idx, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            return idx, dev["name"]
    raise RuntimeError("Kein Audio-Eingangsgerät gefunden.")


def find_output_device() -> str | None:
    """Name des ersten verfügbaren Audio-Ausgangs, oder None."""
    for dev in sd.query_devices():
        if dev["max_output_channels"] > 0:
            return dev["name"]
    return None
