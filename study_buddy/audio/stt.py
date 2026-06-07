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

    def record_and_transcribe(self, context: str | None = None) -> str:
        """PTT-Aufnahme und Transkription in einem Schritt.

        context wird als initial_prompt an Whisper übergeben und biast die
        Transkription zum Fachvokabular des aktuellen Topics.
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

            def _cb(indata: np.ndarray, _f: int, _t: object, _s: object) -> None:
                frames.append(indata.copy())

            with sd.InputStream(
                device=self._audio_device_idx,
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="float32",
                callback=_cb,
            ):
                while not released.is_set():
                    time.sleep(0.02)
        finally:
            listener.stop()

        if not frames:
            return ""

        audio = np.concatenate(frames).flatten()
        console.print("[dim]Transkribiere...[/dim]")
        segments, _ = self._model.transcribe(audio, language="de", initial_prompt=context)
        transcript = " ".join(seg.text for seg in segments).strip()
        console.print(f"[dim]>[/dim] {transcript}")
        return transcript


def _find_input_device(preference: str | None = None) -> tuple[int, str]:
    """Audio-Eingang suchen. Präferenz: WASAPI > andere > WDM-KS (letzter Ausweg).

    Nötig weil PortAudio auf Windows keinen Default-Device (-1) liefert.
    """
    devices = sd.query_devices()
    hostapis = sd.query_hostapis()
    wasapi_idx = next((i for i, h in enumerate(hostapis) if "WASAPI" in h["name"]), -1)
    wdm_ks_idx = next((i for i, h in enumerate(hostapis) if "WDM-KS" in h["name"]), -1)
    ds_idx = next((i for i, h in enumerate(hostapis) if "DirectSound" in h["name"]), -1)

    _LOW_PRIO = {wdm_ks_idx, ds_idx} - {-1}

    def _priority(dev: dict) -> int:
        if dev["hostapi"] == wasapi_idx:
            return 0
        if dev["hostapi"] not in _LOW_PRIO:
            return 1  # MME o. ä.
        return 2  # WDM-KS / DirectSound als letzter Ausweg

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

    candidates = sorted(
        [(i, d) for i, d in enumerate(devices) if d["max_input_channels"] > 0],
        key=lambda x: _priority(x[1]),
    )
    if not candidates:
        raise RuntimeError("Kein Audio-Eingangsgerät gefunden.")
    idx, dev = candidates[0]
    if dev["hostapi"] in _LOW_PRIO:
        api_name = hostapis[dev["hostapi"]]["name"]
        console.print(f"[yellow]⚠ Nur {api_name}-Gerät verfügbar — eingeschränkte Kompatibilität.[/yellow]")
    return idx, dev["name"]


def find_output_device() -> str | None:
    """Name des ersten verfügbaren Audio-Ausgangs, oder None."""
    for dev in sd.query_devices():
        if dev["max_output_channels"] > 0:
            return dev["name"]
    return None
