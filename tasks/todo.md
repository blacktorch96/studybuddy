# Study Buddy — Implementierungsplan

**Erstellt:** 2026-06-07  
**Strategie:** Thin Vertical Slices — jede Iteration ist lauffähig und testbar

---

## Architektur-Überblick

```
study_buddy/
├── cli.py                   # Main-Group + `study`-Command
├── output.py                # Rich Console-Singleton
├── commands/
│   └── session.py           # `study`-Command-Handler
├── services/
│   ├── llm_service.py       # Ollama: Fragen generieren + Antworten bewerten
│   ├── progress_service.py  # JSON-Fortschritt laden/speichern
│   ├── session_service.py   # Session-Loop orchestrieren
│   └── text_loader.py       # Lerntext aus .md/.txt laden
├── audio/
│   ├── stt.py               # faster-whisper (STT)
│   └── tts.py               # Kokoro (TTS)
└── models/
    └── domain.py            # Dataclasses: Confidence, Topic, Question, SessionState
```

**Abhängigkeiten (pyproject.toml):**
- `click`, `rich` — CLI & Output
- `httpx` — Ollama REST-API
- `faster-whisper` — STT (Slice 2)
- `kokoro` (oder `kokoro-onnx`) — TTS (Slice 3)
- `keyboard` oder `pynput` — Hotkey-Handling (Space PTT, Q/Esc Exit)
- `sounddevice`, `numpy` — Audioaufnahme (Slice 2)

---

## Slice 1 — Text-only Walking Skeleton

**Ziel:** Vollständige Session ohne Audio — Tastatureingabe statt Mikrofon, Rich-Print statt TTS.  
**Definition of Done:** `studybuddy study lerntext.md` startet, generiert Fragen via Ollama, nimmt Texteingabe, bewertet und zeigt Feedback; Fortschritt wird in JSON gespeichert; `q` beendet mit Zusammenfassung.

- [x] `pyproject.toml` — Dependencies ergänzen (click, rich, httpx)
- [x] `study_buddy/models/domain.py` — `Confidence` (Enum: richtig/unsicher/falsch), `Topic`, `Question`, `SessionState`
- [x] `study_buddy/output.py` — `console` + `err_console` Singleton
- [x] `study_buddy/services/text_loader.py` — `.md`/`.txt` laden, Topics als Abschnitte extrahieren
- [x] `study_buddy/services/progress_service.py` — JSON laden/speichern; Pfad = `<lerntext>.progress.json`
- [x] `study_buddy/services/llm_service.py` — Ollama-Client; `generate_question()`, `evaluate_answer()`; Modell via Config
- [x] `study_buddy/services/session_service.py` — Session-Loop (Text-Modus): Frage stellen, Input lesen, bewerten, Konfidenz updaten, nächste Frage gewichten
- [x] `study_buddy/commands/session.py` — Click-Command `study`, lädt Text + Fortschritt, startet SessionService
- [x] `study_buddy/cli.py` — Main-Group mit `--verbose`, `--model`, `version_option`; registriert `study`
- [ ] Manueller End-to-End-Test mit Ollama (erfordert laufendes Ollama)

---

## Slice 2 — Audio-Eingabe (STT)

**Ziel:** Mikrofon-Eingabe ersetzt Tastatur-Input. Push-to-talk via Space-Taste.  
**Definition of Done:** Nutzer hält Space, spricht, lässt los — Transkript erscheint in Rich, Session läuft weiter.

- [ ] `study_buddy/audio/stt.py` — `FasterWhisperSTT`: Modell konfigurierbar (CLI `--whisper-model`), `record_and_transcribe()` mit PTT
- [ ] `sounddevice`/`numpy` in `pyproject.toml`; `faster-whisper` ergänzen
- [ ] Keyboard-Hotkey für Space (PTT) und Q/Esc (Beenden) — `pynput` oder `keyboard`
- [ ] `session_service.py` — Input-Strategie austauschbar machen (Text vs. Audio, kein if/else-Knoten überall)
- [ ] `commands/session.py` — `--text-mode`-Flag zum Deaktivieren von Audio (für Tests/Fallback)
- [ ] Manueller Test: Aufnahme → Transkript → Bewertung

---

## Slice 3 — Audio-Ausgabe (TTS)

**Ziel:** Kokoro ersetzt Rich-Print für Fragen und Feedback.  
**Definition of Done:** Fragen und Feedback werden gesprochen; Rich-Print läuft parallel als visuelles Echo.

- [ ] `study_buddy/audio/tts.py` — `KokoroTTS`: `speak(text: str)`, synchron blockierend
- [ ] `kokoro-onnx` in `pyproject.toml`
- [ ] `session_service.py` — Output-Strategie analog zu Input (TTS vs. Print)
- [ ] `--text-mode` deaktiviert auch TTS
- [ ] Manueller Test: gesprochene Frage, gesprochenes Feedback

---

## Slice 4 — Should-haves

**Ziel:** Schwierigkeitsanpassung und Session-Zusammenfassung.

- [ ] `llm_service.py` — Schwierigkeitsgrad-Parameter in Prompt: Verständnis vs. Transfer
- [ ] `session_service.py` — Schwierigkeit automatisch anheben wenn Konfidenz steigt
- [ ] `session_service.py` — `build_summary()`: Anzahl Fragen, Konfidenzverteilung, offene Schwächen
- [ ] Zusammenfassung wird gesprochen (TTS) + als Rich-Panel gezeigt
- [ ] Fortschritt aus Vorsession wird beim Start erwähnt (schwache Themen)

---

## Offene Fragen / Spikes

- [ ] Kokoro-ONNX: Windows-Kompatibilität und deutsche Stimme prüfen — ggf. Fallback auf pyttsx3
- [ ] gemma4:12b Prompt-Engineering: Wie viel Lerntext-Kontext verarbeitet das Modell stabil?
- [ ] Signalwort-Erkennung im Transkript (z. B. "Beenden", "Hinweis") — reicht einfaches `str.lower().contains()`?

---

## Review

<!-- Nach Implementierung: Was war anders als geplant? Lessons Learned? -->
