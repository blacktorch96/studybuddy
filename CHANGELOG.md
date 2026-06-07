# Changelog

## [Unreleased]

### Added
- Slice 3: Audio-Ausgabe via Coqui XTTS-v2 (TTS)
- `study_buddy/audio/tts.py` — `CoquiTTS` mit `speak(text)` über sounddevice
- `--no-tts` Flag zum Deaktivieren der Sprachausgabe
- `--tts-speaker` und `--tts-device` CLI-Optionen
- Output-Strategie in `SessionService` austauschbar (`speak_fn: Callable[[str], None]`)
- Fragen, Hinweise und Feedback werden nun laut vorgelesen

## [0.2.0] — 2026-06-07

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
