# Concept Document: Study Buddy

**System Name:** Study Buddy  
**Version:** 0.2 (Concept)  
**Datum:** 2026-06-07

---

## 1. System Context (C4 Level 1)

**Akteure:**
- **Lernender (Primärnutzer):** Eine Person, die sich per Spracheingabe mit dem System unterhält, um Lerninhalte zu festigen und abgefragt zu werden.

**Integrationsschnittpunkte:**
- Spracherkennungsdienst: Wandelt die gesprochene Antwort des Nutzers in Text um
- Sprachsynthese-Dienst: Liest Fragen und Feedback laut vor
- Sprachmodell (LLM): Generiert Fragen, bewertet Antworten, gibt Korrekturen und Erklärungen

**Systemboundary (In Scope):**
- Laden und Verwalten von Lerntexten (z. B. Markdown- oder Textdateien)
- Sprachbasierter Frage-Antwort-Dialog
- Dynamische, on-the-fly Fragengenerierung durch das LLM je Session
- Automatische Bewertung und Korrektur von Antworten
- Persistente Fortschrittsspeicherung über Sessions hinaus (JSON-Datei)
- Gewichteter Fragepool: schwache Themen werden häufiger wiederholt
- Sessionzusammenfassung mit Fortschrittsübersicht

**Nicht im Scope (Out of Scope):**
- Grafische Benutzeroberfläche (GUI)
- Multi-User-Betrieb
- Eigene Verwaltung von Nutzerprofilen oder Lernplänen
- Echtzeit-Streaming der Audiowiedergabe
- Vollständiger SRS-Algorithmus (z. B. SM-2 wie in Anki)

---

## 2. Funktionale Anforderungen (MoSCoW)

**Must have:**
- Das System soll Lerntexte aus Dateien laden und als Grundlage für Fragen nutzen.
- Das System soll Fragen dynamisch je Session durch das LLM generieren (on-the-fly, nicht vorab).
- Das System soll bereits gestellte Fragen der aktuellen Session im Kontext mitführen, um Wiederholungen zu vermeiden.
- Das System soll gesprochene Antworten des Nutzers entgegennehmen und in Text umwandeln.
- Das System soll Antworten des Nutzers als richtig, teilweise richtig oder falsch bewerten.
- Das System soll bei falschen oder unvollständigen Antworten eine Korrektur und Erklärung ausgeben.
- Das System soll Fragen und Feedback per Sprache ausgeben.
- Das System soll den Lernfortschritt (Konfidenz je Thema) persistent in einer JSON-Datei speichern.
- Das System soll die Session laufen lassen, bis der Nutzer sie aktiv beendet.
- Das System soll bei der Fragengenerierung schwache Themen (Konfidenz: falsch/unsicher) bevorzugen.

**Should have:**
- Das System soll den Schwierigkeitsgrad der Fragen anpassen (Verständnis vs. Transfer/Anwendung).
- Das System soll am Ende einer Session eine mündliche Zusammenfassung ausgeben (neu gelernt, verbessert, noch offen).
- Das System soll den Fortschritt beim Start einer neuen Session laden und nahtlos fortsetzen.

**Could have:**
- Das System soll dem Nutzer erlauben, gezielt ein Themengebiet des Lerntexts auszuwählen.
- Das System soll Hinweise geben können, ohne die vollständige Antwort zu verraten.
- Das System soll erkennen, wenn der Nutzer pausiert oder keine Antwort gibt, und nachfragen.
- Das System soll eine lesbare Fortschrittsübersicht als Textdatei exportieren können.

**Won't have (this time):**
- Vollständiger SRS-Algorithmus mit Intervallberechnung (z. B. SM-2 wie in Anki)
- Automatische Bewertung von handschriftlichen oder zeichnerischen Inhalten
- Integration mit Lernplattformen (z. B. Moodle, ILIAS)
- Mobile App oder Web-Interface

---

## 3. Use Cases

### UC-01: Lernsession starten

- **Akteur:** Lernender
- **Trigger:** Nutzer startet das Programm und gibt den Pfad zur Lerntextdatei an.
- **Ablauf:**
  1. System lädt die Lerntextdatei.
  2. System lädt die zugehörige Fortschrittsdatei (falls vorhanden) und ermittelt schwache Themen.
  3. System begrüßt den Nutzer per Sprache, nennt ggf. offene Schwerpunkte aus der letzten Session.
  4. System generiert die erste Frage dynamisch via LLM — bevorzugt aus schwachen Themenbereichen.
- **Ergebnis:** Die Lernsession ist aktiv, Fortschritt aus Voressions ist berücksichtigt.

---

### UC-02: Frage beantworten und Feedback erhalten

- **Akteur:** Lernender
- **Trigger:** System hat eine Frage gestellt; Nutzer drückt Push-to-talk und beginnt zu sprechen.
- **Ablauf:**
  1. System nimmt die Spracheingabe des Nutzers auf (Push-to-talk).
  2. System wandelt die Spracheingabe in Text um.
  3. System bewertet die Antwort anhand des Lerntexts und klassifiziert sie: richtig / unsicher / falsch.
  4. System aktualisiert die Konfidenz des betroffenen Themas im Fortschrittsspeicher.
  5. System gibt mündliches Feedback: Lob bei richtiger Antwort, Korrektur und Erklärung bei falscher oder unvollständiger Antwort.
  6. System generiert die nächste Frage dynamisch — unter Berücksichtigung der Themengewichtung und der bereits gestellten Fragen dieser Session.
- **Ergebnis:** Nutzer hat Feedback erhalten, Fortschritt ist aktualisiert, nächste Frage folgt automatisch.

---

### UC-03: Hint anfordern

- **Akteur:** Lernender
- **Trigger:** Nutzer sagt ein vordefiniertes Signalwort (z. B. „Hinweis" oder „Ich weiß es nicht").
- **Ablauf:**
  1. System erkennt das Signalwort.
  2. System gibt einen teilweisen Hinweis, ohne die vollständige Antwort zu nennen.
  3. Nutzer kann erneut antworten.
- **Ergebnis:** Nutzer erhält Unterstützung, ohne die Lösung direkt genannt zu bekommen.

---

### UC-04: Session beenden und Zusammenfassung erhalten

- **Akteur:** Lernender
- **Trigger:** Nutzer sagt ein Signalwort (z. B. „Beenden") — die Session läuft sonst unbegrenzt.
- **Ablauf:**
  1. System erkennt das Signalwort und beendet die Frageschleife.
  2. System speichert den aktualisierten Fortschritt in die JSON-Datei.
  3. System erstellt eine Auswertung der Session: Anzahl Fragen, Konfidenzverteilung, Themenbereiche mit verbleibenden Schwächen.
  4. System gibt die Zusammenfassung mündlich aus.
- **Ergebnis:** Fortschritt ist gespeichert; Nutzer kennt seinen Lernstand und offene Schwerpunkte für die nächste Session.

---

## 4. Datenfluss

**Erstellte Daten:**
- Transkribierter Text der Nutzerantworten (temporär, nur im Arbeitsspeicher der Session)
- Dynamisch generierte Fragen und Bewertungsergebnisse (temporär innerhalb der Session)
- Aktualisierter Lernfortschritt je Thema mit Konfidenz-Klassifikation (persistent, JSON-Datei)
- Sessionzusammenfassung (mündlich ausgegeben, optional als Textdatei exportierbar)

**Gelesene Daten:**
- Lerntextdatei (vom Nutzer bereitgestellt, lokal)
- Fortschrittsdatei aus Vorsession (lokal, JSON)
- Gesprochene Spracheingabe des Nutzers (Mikrofon)

**Woher / Wohin:**
- Lerntext: lokales Dateisystem → System → LLM (Kontext für Fragengenerierung & Bewertung)
- Fortschritt: lokales Dateisystem → System (lesen) → System (aktualisieren) → lokales Dateisystem (schreiben)
- Spracheingabe: Mikrofon → Spracherkennung → Text → LLM
- Ausgabe: LLM → Text → Sprachsynthese → Lautsprecher

**Datensensitivität (DSGVO):**
- Vollständig lokaler Betrieb — kein externer Datentransfer. Keine DSGVO-Relevanz.
- Fortschrittsdaten enthalten keine personenbezogenen Daten (nur Themen und Konfidenzwerte).

---

## 5. Nicht-funktionale Anforderungen

**Performance:**
- Antwortzeit vom Ende der Spracheingabe bis zur ersten hörbaren Ausgabe: unter 5 Sekunden (angestrebtes Ziel für flüssigen Dialog).
- Transkription: möglichst kurz nach Ende der Aufnahme, da Push-to-talk keine Echtzeit-Erkennung erfordert.
- LLM-Antwortzeit (Fragengenerierung + Bewertung): unter 10 Sekunden auf lokaler Hardware mit 16 GB VRAM.

**Sicherheit:**
- Keine Authentifizierung erforderlich (Single-User, lokales Tool).
- Keine API-Keys erforderlich — vollständig lokaler Betrieb ohne externe Dienste.

**Verfügbarkeit:**
- Lokales Werkzeug ohne Netzwerkabhängigkeit. Verfügbarkeit abhängig nur von lokaler Hardware.

**Skalierbarkeit:**
- Kein Mehrbenutzerbetrieb geplant. Lerntexte typischer Größe (Lernzettel, Zusammenfassungen) passen vollständig in den LLM-Kontext; kein Chunking erforderlich.

**Compliance:**
- Vollständig lokaler Betrieb — keine externen Nutzungsbedingungen relevant.

---

## 6. Annahmen & Rahmenbedingungen

**Annahmen:**
- Der Nutzer besitzt ein funktionsfähiges Mikrofon und Lautsprecher.
- Lerntexte werden vom Nutzer selbst in einem lesbaren Format (Plaintext, Markdown) bereitgestellt.
- Der Nutzer spricht Deutsch klar und verständlich.
- Das System wird auf einem Windows-Desktop-PC mit NVIDIA GPU (16 GB VRAM) betrieben.
- Ollama mit `gemma4:12b` ist lokal installiert und verfügbar.
- `faster-whisper` mit einem geeigneten Modell ist lokal verfügbar.

**Rahmenbedingungen:**
- Privates Lernwerkzeug — kein kommerzieller Einsatz.
- Vollständig lokaler Betrieb — keine Cloud-Dienste, kein Internetzugang erforderlich.
- Aufnahmemodus: Push-to-talk (Phase 1); automatische Stille-Erkennung als spätere Erweiterung.
- Fortschrittsspeicherung: JSON-Datei im selben Verzeichnis wie der Lerntext (kein Datenbank-Setup erforderlich).
