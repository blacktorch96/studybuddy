# Study Buddy

Lokales sprachbasiertes Lernwerkzeug. Lädt Lerntexte (Markdown/Plaintext), generiert Fragen per LLM (Ollama), nimmt Antworten entgegen und speichert den Lernfortschritt persistent.

## Voraussetzungen

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) als Package-Manager
- [Ollama](https://ollama.com/) lokal installiert und gestartet

## Installation

```bash
uv pip install -e .
```

## Benutzung

```bash
uv run studybuddy study mein-lerntext.md
```

Optionen:

```bash
uv run studybuddy study mein-lerntext.md --model gemma4:12b --ollama-url http://localhost:11434
```

### Steuerung während der Session

| Eingabe | Aktion |
|---|---|
| Antwort tippen + Enter | Antwort abschicken |
| `hinweis` | Tipp anfordern, ohne Lösung zu verraten |
| `beenden` / `q` | Session beenden und Zusammenfassung anzeigen |
| Ctrl+C | Session sofort abbrechen |

## Lerntext-Format

Markdown-Dateien mit `#`- oder `##`-Überschriften. Jede Überschrift wird als eigenes Thema behandelt:

```markdown
# Photosynthese
Pflanzen wandeln Licht mithilfe von Chlorophyll in Glukose und Sauerstoff um.

## Zellatmung
Zellen bauen Glukose zu ATP ab und setzen dabei CO₂ und Wasser frei.
```

Fortschritt wird automatisch als `<dateiname>.progress.json` neben dem Lerntext gespeichert.

## Projektstruktur

```
study_buddy/
├── cli.py                   # Einstiegspunkt (Click Main-Group)
├── output.py                # Rich Console-Singleton
├── commands/session.py      # `study`-Command
├── models/domain.py         # Datenmodelle (Confidence, Topic, SessionState)
└── services/
    ├── text_loader.py       # Lerntext → Topics
    ├── progress_service.py  # JSON-Fortschritt laden/speichern
    ├── llm_service.py       # Ollama: Fragen generieren + Antworten bewerten
    └── session_service.py   # Session-Loop
```

## Roadmap

- **Slice 2:** Audio-Eingabe — faster-whisper, Push-to-talk via Space
- **Slice 3:** Audio-Ausgabe — Kokoro TTS (lokal, neural)
- **Slice 4:** Schwierigkeitsanpassung + Session-Zusammenfassung per Sprache
