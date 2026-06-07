# Windows Audio mit sounddevice / PortAudio — Erfahrungsbericht

Erarbeitet im Kontext StudyBuddy (2026-06). Plattform: Windows 11, sounddevice 0.4.x, PortAudio v19.

---

## TL;DR

- **WDM-KS-Geräte** unterstützen PortAudios Blocking-API nicht → immer **Callback-Modus** verwenden
- **WASAPI bevorzugen** bei der Device-Auswahl
- **Device `-1`** (PortAudio-Default) ist auf Windows oft nicht gesetzt → explizit enumerieren

---

## Häufige Fehler und Ursachen

### `PortAudioError: Error querying device -1`

PortAudio hat auf Windows keinen Standard-Device gesetzt. `sd.default.device` ist `-1`.

**Fix:** Geräte enumerieren und explizit übergeben:
```python
import sounddevice as sd

def find_input_device() -> int:
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            return i
    raise RuntimeError("Kein Eingangsgerät gefunden")
```

### `PortAudioError: Blocking API not supported yet [Windows WDM-KS error -9999]`

WDM-KS (Windows Kernel Streaming) ist ein Low-Level-Treiber, der PortAudios blockierende Read/Write-API nicht implementiert.

**Fehlerbild:**
```
sounddevice.PortAudioError: Error opening InputStream: Unanticipated host error [PaErrorCode -9999]:
'Blocking API not supported yet' [Windows WDM-KS error -9999]
```

**Fix:** Callback-Modus statt `stream.read()`:
```python
# ❌ Blocking — schlägt bei WDM-KS fehl
with sd.InputStream(device=idx, ...) as stream:
    data, _ = stream.read(1024)  # RuntimeError auf WDM-KS

# ✅ Callback — funktioniert mit allen Host-APIs
frames = []

def callback(indata, frame_count, time_info, status):
    frames.append(indata.copy())

with sd.InputStream(device=idx, ..., callback=callback):
    time.sleep(duration)
```

---

## Host-APIs auf Windows

PortAudio unterstützt auf Windows mehrere Host-APIs. Priorität für sounddevice-Nutzung:

| Host-API | Blocking | Callback | Latenz | Empfehlung |
|---|---|---|---|---|
| **WASAPI** | ✅ | ✅ | niedrig | ✅ Bevorzugen |
| **MME** | ✅ | ✅ | hoch | OK als Fallback |
| **DirectSound** | ✅ | ✅ | mittel | OK |
| **WDM-KS** | ❌ | ✅ | sehr niedrig | Nur Callback! |

### WASAPI-Device bevorzugen

```python
import sounddevice as sd

def find_input_device_prefer_wasapi() -> tuple[int, str]:
    devices = sd.query_devices()
    hostapis = sd.query_hostapis()

    wasapi_idx = next((i for i, h in enumerate(hostapis) if "WASAPI" in h["name"]), -1)
    wdm_ks_idx = next((i for i, h in enumerate(hostapis) if "WDM-KS" in h["name"]), -1)

    def priority(dev):
        if dev["hostapi"] == wasapi_idx:
            return 0
        if dev["hostapi"] != wdm_ks_idx:
            return 1
        return 2  # WDM-KS als letzter Ausweg

    candidates = sorted(
        [(i, d) for i, d in enumerate(devices) if d["max_input_channels"] > 0],
        key=lambda x: priority(x[1]),
    )
    if not candidates:
        raise RuntimeError("Kein Eingangsgerät gefunden")
    return candidates[0][0], candidates[0][1]["name"]
```

### Host-API eines Geräts abfragen

```python
devices = sd.query_devices()
hostapis = sd.query_hostapis()

for i, dev in enumerate(devices):
    api_name = hostapis[dev["hostapi"]]["name"]
    print(f"[{i}] {dev['name']} — {api_name}")
```

---

## Chunk-basierte Aufnahme mit Callback + Queue

Für Pegel-Messung oder andere chunk-weise Verarbeitung:

```python
import queue
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000
CHUNK_S = 0.5
chunk_samples = int(SAMPLE_RATE * CHUNK_S)

chunk_q: queue.Queue[np.ndarray] = queue.Queue()

def callback(indata, frames, time, status):
    chunk_q.put(indata.copy())

with sd.InputStream(
    device=device_idx,
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
    blocksize=chunk_samples,   # callback genau alle CHUNK_S Sekunden
    callback=callback,
):
    for _ in range(n_chunks):
        data = chunk_q.get(timeout=CHUNK_S + 1.0)
        peak_dbfs = 20 * np.log10(np.max(np.abs(data)) + 1e-9)
        print(f"{peak_dbfs:+.1f} dBFS")
```

---

## Pegel-Schwellwerte (dBFS)

| Bereich | Bedeutung |
|---|---|
| > −40 dBFS | Normales Sprachsignal |
| −60 bis −40 dBFS | Schwach — Mikrofon-Lautstärke erhöhen |
| < −60 dBFS | Kein Signal — stummgeschaltet oder falsches Gerät |

```python
peak = float(np.max(np.abs(audio_chunk)))
dbfs = 20 * np.log10(peak + 1e-9)  # 1e-9 verhindert log(0)
```

---

## Sounddevice-Ausgabe (Playback)

sounddevice akzeptiert float32 in `[-1, 1]` direkt:

```python
import sounddevice as sd
import numpy as np

audio_float32 = ...  # shape (n_samples,), Werte in [-1, 1]
sd.play(audio_float32, samplerate=22050)
sd.wait()  # blockiert bis Wiedergabe fertig
```

Für int16-PCM (z. B. aus wave-Datei):
```python
audio_int16 = np.frombuffer(raw_bytes, dtype=np.int16)
audio_float32 = audio_int16.astype(np.float32) / 32768.0
```
