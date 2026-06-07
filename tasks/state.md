# Study Buddy — Projektstatus

**Version:** 0.2.0  
**Letzte Phase:** Slice 2 abgeschlossen (Audio-Eingabe STT)  
**Datum:** 2026-06-07

---

## Addon-Status

| Komponente        | Status     | Notiz                                      |
|-------------------|------------|--------------------------------------------|
| CLI-Gerüst        | ✅ fertig  | `studybuddy study <lerntext>`              |
| Domain-Modelle    | ✅ fertig  |                                            |
| Text-Loader       | ✅ fertig  |                                            |
| Progress-Service  | ✅ fertig  | `<datei>.progress.json`                    |
| LLM-Service       | ✅ fertig  | Ollama + gemma4:12b, konfigurierbar        |
| Session-Service   | ✅ fertig  | Text-Modus, Slice 1                        |
| STT (Whisper)     | ✅ fertig  | faster-whisper, PTT (Space), Q/Esc=Quit    |
| TTS (Kokoro)      | ⬜ offen   |                                            |
| Keyboard-Control  | ✅ fertig  | Space = PTT, Q/Esc = Beenden (via pynput)  |

---

## Offene Bugs

keine

---

## Entscheidungen

- Text-only MVP zuerst, Audio schrittweise (Thin Vertical Slice)
- Whisper-Modell als CLI-Option konfigurierbar (kein fester Default)
- TTS: Kokoro (lokal, neural)
- Steuerung: Keyboard-Hotkeys + Sprach-Signalwörter
- Fortschritt: JSON-Datei im Verzeichnis des Lerntexts
- LLM: Ollama lokal, Modell konfigurierbar (Default: gemma4:12b)
