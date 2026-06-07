# Changelog

## [Unreleased]

### Added
- Slice 3: Audio-Ausgabe via Piper TTS (lokal, ONNX, Python-3.13-kompatibel)
- `study_buddy/audio/tts.py` — `PiperTTS` mit automatischem Stimm-Download und `speak(text)` via sounddevice
- `--no-tts` Flag zum Deaktivieren der Sprachausgabe
- `--tts-voice` CLI-Option (Standard: `de_DE-thorsten-medium`)
- `list-tts-speakers` Command: Piper-Stimmen auflisten mit `--lang`-Filter
- Output-Strategie in `SessionService` austauschbar (`speak_fn: Callable[[str], None]`)
- Fragen, Hinweise und Feedback werden nun laut vorgelesen

### Changed
- TTS-Engine von Coqui XTTS-v2 auf Piper gewechselt (Coqui unterstützt Python ≥ 3.12 nicht)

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
