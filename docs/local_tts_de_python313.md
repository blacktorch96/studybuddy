# Lokale Deutsche TTS mit Python 3.13 — Erfahrungsbericht

Erarbeitet im Kontext StudyBuddy (2026-06). Ziel: vollständig lokale, neuronale Sprachausgabe auf Deutsch ohne Cloud-Dienste.

---

## TL;DR

**piper-tts** (`pip install piper-tts`) ist die einzige stabile Option für **lokales Deutsch-TTS mit Python 3.13** (Stand 2026).

---

## Getestete Optionen

### ❌ Kokoro (`kokoro`)

- **Problem:** Kein Deutsch. Unterstützte Sprachen: Englisch (US/UK), Japanisch, Chinesisch, Spanisch, Französisch, Hindi, Italienisch, Portugiesisch, Koreanisch.
- **Fazit:** Für englische Projekte geeignet, für Deutsch unbrauchbar.

### ❌ Coqui TTS / XTTS-v2 (`TTS>=0.22`)

- **Problem:** Harte Versionsbeschränkung in `setup.py`: `python >= 3.9 and < 3.12`. Bricht den Build unter Python 3.13.
- **Fehlerbild:**
  ```
  RuntimeError: TTS requires python >= 3.9 and < 3.12 but your Python version is 3.13.1
  ```
- **Fazit:** Technisch gute Qualität, unterstützt Deutsch — aber nicht Python-3.13-kompatibel (Stand 2026). Prüfen ob Idiap-Fork (`coqui-tts`) inzwischen unterstützt wird.

### ✅ piper-tts

- **Paket:** `piper-tts` auf PyPI
- **Aktuelle Version:** `1.x` (nicht das Datumsformat `2023.11.14.x` — das ist ein CLI-Release-Tag, nicht die PyPI-Version)
- **Python-Kompatibilität:** 3.9–3.13 ✅
- **Deutsche Stimmen:** `de_DE-thorsten-medium`, `de_DE-kerstin-medium`, u. a.
- **Basis:** ONNX Runtime — kein PyTorch-Konflikt, keine CUDA-Abhängigkeit

---

## piper-tts: Korrekte Verwendung

### Installation

```toml
# pyproject.toml
dependencies = ["piper-tts>=1.0"]
```

### Modul-Struktur (tatsächlich vorhanden)

| Was man erwartet | Was tatsächlich existiert |
|---|---|
| `piper.download` | `piper.download_voices` |
| `piper.voice.PiperVoice.synthesize_stream_raw()` | existiert nicht |
| `PiperVoice.synthesize(text, wav_file)` | falsche Signatur |

### `synthesize()` API

```python
from piper.voice import PiperVoice

voice = PiperVoice.load("de_DE-thorsten-medium.onnx")

# synthesize() gibt Iterable[AudioChunk] zurück — NICHT void
for chunk in voice.synthesize("Hallo Welt"):
    # chunk.audio_float_array  → float32 numpy array in [-1, 1]
    # chunk.sample_rate        → z. B. 22050
    # chunk.audio_int16_bytes  → rohe PCM-Bytes
    pass
```

Für Sounddevice-Wiedergabe:
```python
import numpy as np
import sounddevice as sd

chunks = list(voice.synthesize(text))
audio = np.concatenate([c.audio_float_array for c in chunks])
sd.play(audio, samplerate=voice.config.sample_rate)
sd.wait()
```

### Stimmen herunterladen

```python
from piper.download_voices import URL_FORMAT, VOICE_PATTERN, download_voice
from pathlib import Path

# Einfach via eingebauter Funktion:
download_voice("de_DE-thorsten-medium", Path("~/.cache/piper").expanduser())

# Oder manuell via URL_FORMAT (für eigene Progress-Bar):
m = VOICE_PATTERN.match("de_DE-thorsten-medium")
url = URL_FORMAT.format(
    lang_family=m.group("lang_family"),
    lang_code=f"{m.group('lang_family')}_{m.group('lang_region')}",
    voice_name=m.group("voice_name"),
    voice_quality=m.group("voice_quality"),
    extension=".onnx",
)
```

Stimmliste abrufen (erfordert Internetzugang):
```python
import httpx, json

resp = httpx.get(
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/voices.json?download=true",
    follow_redirects=True, timeout=30,
)
voices = resp.json()
german = sorted(k for k in voices if k.startswith("de_DE"))
```

---

## numpy und Python 3.13

numpy `<2.0` hat keine Pre-Built Wheels für Python 3.13 → Build aus Source schlägt fehl (kein C-Compiler installiert).

```toml
# pyproject.toml — numpy >= 2.0 erzwingen
dependencies = ["numpy>=2.0"]
```

**Achtung:** Falls ein anderes Paket `numpy<2.0` als harte Abhängigkeit hat (z. B. piper-tts 1.x tut das nicht, aber prüfen!), entsteht ein Konflikt. In dem Fall `uv pip install` Fehlermeldung genau lesen.

---

## setuptools: mehrere Top-Level-Pakete

Wenn neben dem eigentlichen Package ein `data/`-Verzeichnis im Root liegt, schlägt der Build mit folgendem Fehler fehl:

```
error: Multiple top-level packages discovered in a flat-layout: ['data', 'study_buddy'].
```

Fix in `pyproject.toml`:
```toml
[tool.setuptools.packages.find]
include = ["mypackage*"]
```
