# Study Buddy

Lokales sprachbasiertes Lernwerkzeug. Lädt Lerntexte (Markdown/Plaintext), generiert Fragen per LLM (Ollama), nimmt Antworten per Sprache oder Tastatur entgegen und speichert den Lernfortschritt persistent.

## Voraussetzungen

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) als Package-Manager
- [Ollama](https://ollama.com/) lokal installiert und gestartet (`ollama serve`)
- NVIDIA GPU (RTX 5000 / Blackwell oder neuer): CUDA 12.8 + Treiber ≥ 572.x

## Installation

```bash
uv pip install -e .
```

## Benutzung

### Lernsession starten

```bash
# Standard: Audio-Modus (Whisper base-Modell, CUDA)
uv run studybuddy study mein-lerntext.md

# Text-Modus (Tastatureingabe, kein Mikrofon)
uv run studybuddy study mein-lerntext.md --text-mode

# Spezifisches Whisper-Modell und Mikrofon
uv run studybuddy study mein-lerntext.md --whisper-model small --audio-device Jabra

# LLM-Prompts und Antwortzeiten anzeigen
uv run studybuddy -v study mein-lerntext.md
```

**Optionen `study`-Command:**

| Option | Standard | Beschreibung |
|---|---|---|
| `--model` | `gemma4:12b` | Ollama-Modell für Fragen und Bewertung |
| `--ollama-url` | `http://localhost:11434` | Ollama-API-Adresse |
| `--text-mode` | aus | Tastatureingabe statt Mikrofon (kein Audio) |
| `--whisper-model` | `base` | Whisper-Modellgröße: `tiny` / `base` / `small` / `medium` / `large` |
| `--whisper-device` | `cuda` | Whisper-Rechengerät: `cuda` oder `cpu` |
| `--audio-device` | automatisch | Mikrofon: Name (Teilstring) oder Index, z. B. `Jabra` oder `21` |
| `--no-tts` | aus | Sprachausgabe deaktivieren |
| `--tts-voice` | `de_DE-thorsten-medium` | Piper-Stimme (beim ersten Start heruntergeladen) |

**Globale Optionen (vor dem Subcommand):**

| Option | Beschreibung |
|---|---|
| `-v`, `--verbose` | Debug-Logging: zeigt LLM-Prompts und Response-Zeiten |
| `--version` | Versionsnummer ausgeben |

### Steuerung während der Session

| Aktion | Audio-Modus | Text-Modus |
|---|---|---|
| Antwort geben | Space halten → sprechen → loslassen | Eingabe tippen + Enter |
| Tipp anfordern | „hinweis" sprechen | `hinweis` tippen |
| Session beenden | „beenden" sprechen oder Q/Esc | `beenden` / `q` tippen |
| Sofortabbruch | Ctrl+C | Ctrl+C |

Wird im Audio-Modus kein Text erkannt, erscheint eine Hinweismeldung und die Aufnahme kann sofort neu gestartet werden.

### Audio-Geräte auflisten

```bash
uv run studybuddy list-audio
```

Gibt alle verfügbaren Eingabe- und Ausgabegeräte mit Index und Host-API aus. WDM-KS-Geräte werden rot markiert (nur Callback-Modus, nicht als `--audio-device` geeignet). Den Index direkt als `--audio-device` verwenden:

```bash
uv run studybuddy study mein-lerntext.md --audio-device 3
```

### Mikrofon-Diagnose

Wenn keine Spracheingabe erkannt wird:

```bash
# Alle Mikrofone auflisten + Pegel 3 Sekunden messen
uv run studybuddy check-audio

# Bestimmtes Gerät testen
uv run studybuddy check-audio --audio-device Jabra
uv run studybuddy check-audio --audio-device 21
```

Die Diagnose zeigt einen Live-Pegelbalken (rot = kein Signal / stummgeschaltet, gelb = schwach, grün = gut) und gibt einen Hinweis auf Windows-Soundeinstellungen falls kein Signal erkannt wird.

## Lerntext-Format

Markdown-Dateien mit `#`- oder `##`-Überschriften. Jede Überschrift wird als eigenes Thema behandelt:

```markdown
# Photosynthese
Pflanzen wandeln Licht mithilfe von Chlorophyll in Glukose und Sauerstoff um.

## Zellatmung
Zellen bauen Glukose zu ATP ab und setzen dabei CO₂ und Wasser frei.
```

Fortschritt wird automatisch als `<dateiname>.progress.json` neben dem Lerntext gespeichert. Themen mit niedriger Konfidenz werden in der nächsten Session häufiger abgefragt.

## Projektstruktur

```
study_buddy/
├── cli.py                    # Einstiegspunkt (Click Main-Group)
├── output.py                 # Rich Console-Singleton
├── commands/
│   ├── session.py            # `study`-Command
│   └── audio.py              # `check-audio`-Command
├── audio/
│   ├── stt.py                # FasterWhisperSTT — PTT-Aufnahme + Transkription
│   └── tts.py                # PiperTTS — Piper ONNX Sprachausgabe
├── models/domain.py          # Datenmodelle (Confidence, Topic, SessionState)
└── services/
    ├── text_loader.py        # Lerntext → Topics
    ├── progress_service.py   # JSON-Fortschritt laden/speichern
    ├── llm_service.py        # Ollama: Fragen generieren + Antworten bewerten
    └── session_service.py    # Session-Loop (input_fn + speak_fn austauschbar)
```

## Roadmap

- **Slice 4:** Schwierigkeitsanpassung + Session-Zusammenfassung per Sprache
