# Study Buddy — Implementierungsplan

**Erstellt:** 2026-06-07  
**Strategie:** Thin Vertical Slices — jede Iteration ist lauffähig und testbar

---

## Architektur-Überblick

```
study_buddy/
├── cli.py                   # Main-Group + Commands
├── output.py                # Rich Console-Singleton (Breite beim Start erfasst)
├── commands/
│   ├── session.py           # `study`-Command-Handler
│   └── audio.py             # `check-audio`, `list-audio`, `list-tts-speakers`
├── services/
│   ├── llm_service.py       # Ollama: Fragen generieren + Antworten bewerten
│   ├── progress_service.py  # JSON-Fortschritt laden/speichern
│   ├── session_service.py   # Session-Loop orchestrieren
│   └── text_loader.py       # Lerntext aus .md/.txt laden
├── audio/
│   ├── stt.py               # FasterWhisperSTT — PTT-Aufnahme + Transkription
│   └── tts.py               # PiperTTS — Piper ONNX Sprachausgabe
└── models/
    └── domain.py            # Dataclasses: Confidence, Topic, Question, SessionState
```

---

## Slice 1 — Text-only Walking Skeleton ✅

- [x] Domain-Modelle, CLI-Gerüst, LLM-Service, Session-Loop, Fortschritt
- [x] Manueller End-to-End-Test

---

## Slice 2 — Audio-Eingabe (STT) ✅

- [x] `FasterWhisperSTT`: PTT via Space, Q/Esc = Beenden
- [x] Callback-Modus für WDM-KS-Kompatibilität
- [x] WASAPI-Priorisierung bei Device-Auswahl
- [x] `--text-mode`, `--whisper-model`, `--audio-device`
- [x] STT-Retry bei leerem Transkript (Hinweismeldung)

---

## Slice 3 — Audio-Ausgabe (TTS) ✅

- [x] `PiperTTS`: piper-tts ONNX, Deutsch, Python-3.13-kompatibel
- [x] `speak_fn`-Injection in SessionService
- [x] `--no-tts`, `--tts-voice`
- [x] `list-tts-speakers`, `list-audio` Commands
- [x] Stille-Padding gegen Abschneiden (300 ms / 300 ms)
- [x] Signalwort-Erkennung robust gegen Whisper-Satzzeichen (`translate(_PUNCT)`)

---

## Slice 4 — Schwierigkeitsanpassung + Zusammenfassung ← aktuell

- [x] `domain.py` — `difficulty: int` + `recent_results` in `SessionState`, `adjust_difficulty()`
- [x] `llm_service.py` — Schwierigkeitsstufe im Prompt (Verständnis / Anwendung / Transfer)
- [x] `session_service.py` — Schwierigkeit anzeigen, nach Antwort anpassen, Zusammenfassung sprechen
- [ ] Manueller Test

---

## Offene Fragen — beantwortet

| Frage | Antwort |
|---|---|
| Kokoro-ONNX Windows/Deutsch | ❌ kein Deutsch — durch piper-tts ersetzt |
| gemma4:12b Kontext-Limit | Kein Problem bisher; lange Texte ggf. auf erste 500 Zeichen kürzen |
| Signalwort-Erkennung | `.lower().translate(_PUNCT)` reicht — Whisper hängt Punkt an, der wird entfernt |

---

## Review

- TTS-Engine: 3 Iterationen (Kokoro → Coqui → piper-tts) bis Python-3.13-kompatible Lösung
- WDM-KS: Blocking-API nicht unterstützt → Callback-Modus als universelle Lösung
- Windows-Konsole: pynput/sounddevice korrumpiert gemeldete Breite → beim Start einmalig erfassen
- Piper-API: `synthesize()` gibt `Iterable[AudioChunk]` zurück (nicht void); Modul heißt `piper.download_voices`
