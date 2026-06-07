# Changelog

## [Unreleased]

### Added
- Slice 2: Audio-Eingabe via faster-whisper (STT)
- `study_buddy/audio/stt.py` — `FasterWhisperSTT` mit Push-to-Talk (Space) und Q/Esc-Quit
- `--text-mode` Flag zum Deaktivieren von Audio (Fallback/Tests)
- `--whisper-model` und `--whisper-device` CLI-Optionen
- Input-Strategie in `SessionService` austauschbar (`input_fn: Callable[[], str]`)

## [0.1.0] — 2026-06-07

### Added
- Slice 1: Text-only Walking Skeleton
- CLI-Gerüst (`studybuddy study <lerntext>`)
- Domain-Modelle: `Confidence`, `Topic`, `Question`, `SessionState`
- Text-Loader: `.md`/`.txt` mit Abschnitten als Topics
- Progress-Service: JSON-Fortschritt (`<datei>.progress.json`)
- LLM-Service: Ollama-Client, `generate_question()`, `evaluate_answer()`
- Session-Service: Text-Modus Loop mit Gewichtung nach Konfidenz
