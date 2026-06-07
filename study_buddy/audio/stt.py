"""Spracheingabe via faster-whisper und automatischer Spracherkennung (VAD)."""

import queue
import threading

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from pynput import keyboard as pk

from study_buddy.output import console

_VAD_THRESHOLD = 0.02   # RMS-Pegel ab dem Sprache erkannt wird
_SILENCE_SECS = 2.5     # Stille-Dauer bis Aufnahme endet
_MIN_SPEECH_SECS = 0.3  # Kürzer → als Rauschen verworfen
_MAX_SPEECH_SECS = 30.0
_CHUNK_SECS = 0.1       # VAD-Blockgröße
_CMD_PREFIX = "Beenden. Hinweis. Stop."  # Signalwörter immer im Prompt


class FasterWhisperSTT:
    """Automatische Sprachtranskription via faster-whisper + VAD.

    Erkennt Sprache automatisch — kein Tastendruck nötig.
    Q oder Esc → gibt 'beenden' zurück.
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
        """VAD-Aufnahme und Transkription in einem Schritt.

        Wartet auf Sprache, nimmt auf bis zur Stille, transkribiert.
        context wird als initial_prompt an Whisper übergeben (Domain-Vokabular).
        Gibt 'beenden' zurück wenn Q oder Esc gedrückt wird.
        Gibt '' zurück wenn die Aufnahme zu kurz war (Rauschen).
        """
        quit_req = threading.Event()

        def on_press(key: pk.Key | pk.KeyCode) -> bool | None:
            if key == pk.Key.esc or (isinstance(key, pk.KeyCode) and key.char == "q"):
                quit_req.set()
                return False
            return None

        console.print("[dim]Warte auf Sprache... (Q/Esc = Beenden)[/dim]")
        listener = pk.Listener(on_press=on_press)
        listener.start()
        try:
            return _record_vad(self._model, self._audio_device_idx, self.SAMPLE_RATE, context, quit_req)
        finally:
            listener.stop()


def _record_vad(
    model: WhisperModel,
    device_idx: int,
    sample_rate: int,
    context: str | None,
    quit_req: threading.Event,
) -> str:
    """VAD-Schleife: wartet auf Sprache, nimmt auf, transkribiert."""
    chunk_samples = int(sample_rate * _CHUNK_SECS)
    silence_limit = int(_SILENCE_SECS / _CHUNK_SECS)
    max_chunks = int(_MAX_SPEECH_SECS / _CHUNK_SECS)
    chunk_q: queue.Queue[np.ndarray] = queue.Queue()

    def _cb(indata: np.ndarray, _f: int, _t: object, _s: object) -> None:
        chunk_q.put(indata.copy())

    frames: list[np.ndarray] = []
    speech_started = False
    silence_chunks = 0

    with sd.InputStream(
        device=device_idx,
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        blocksize=chunk_samples,
        callback=_cb,
    ):
        while not quit_req.is_set():
            try:
                chunk = chunk_q.get(timeout=0.05)
            except queue.Empty:
                continue
            rms = float(np.sqrt(np.mean(chunk**2)))
            if not speech_started:
                if rms >= _VAD_THRESHOLD:
                    speech_started = True
                    console.print("[red]● Aufnahme läuft...[/red]")
                    frames.append(chunk)
            else:
                frames.append(chunk)
                if rms < _VAD_THRESHOLD:
                    silence_chunks += 1
                    if silence_chunks >= silence_limit:
                        break
                else:
                    silence_chunks = 0
                if len(frames) >= max_chunks:
                    break

    if quit_req.is_set():
        return "beenden"
    if len(frames) < int(_MIN_SPEECH_SECS / _CHUNK_SECS):
        return ""
    audio = np.concatenate(frames).flatten()
    console.print("[dim]Transkribiere...[/dim]")
    prompt = f"{_CMD_PREFIX} {context}".strip() if context else _CMD_PREFIX
    segments, _ = model.transcribe(audio, language="de", initial_prompt=prompt)
    transcript = " ".join(seg.text for seg in segments).strip()
    console.print(f"[dim]>[/dim] {transcript}")
    return transcript


def _find_input_device(preference: str | None = None) -> tuple[int, str]:
    """Audio-Eingang suchen. Präferenz: WASAPI > andere > WDM-KS/DirectSound.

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
