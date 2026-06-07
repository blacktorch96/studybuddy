@CLI.md

## Semantic Anchors

| Anker | Konzept |
|---|---|
| **SOLID SRP** | Eine Verantwortlichkeit pro Datei/Klasse |
| **SSOT** | Daten nur an einer Stelle speichern |
| **YAGNI** | Nichts bauen was nicht jetzt gebraucht wird |
| **DRY** | Keine duplizierte Logik — alle Codepfade fixen |
| **Guard Clause** | Frühe Returns/Raises statt verschachteltem if/else |
| **Fail Fast** | Fehler sofort signalisieren, nie still schlucken |
| **SLAP** | Entweder koordinieren oder Datenzugriff — nie beides |
| **Thin Vertical Slice** | Ende-zu-Ende durch alle Schichten pro Iteration |
| **Audit Trail** | Unveränderlich, mit Zeitstempel und Akteur |
| **Plugin Architecture** | Dynamisch ladbare Module ohne Neustart |
| **Soft Delete** | Markieren statt löschen |
| **Feature Flag** | Laufzeitschalter für optionale Funktionalität |
| **Walking Skeleton** | Dünnstmögliches lauffähiges Gerüst zuerst |
| **Strangler Fig** | Neu neben alt einführen, schrittweise umleiten, alt entfernen |
| **Definition of Done** | Kein Feature gilt als fertig ohne Verifikation |

---

## Python-Konventionen

- Dateien: max. 150 Zeilen — bei Überschreitung aufteilen (→ SOLID SRP)
- Jede Funktion/Methode: Docstring (was tut sie, nicht wie)
- Type Hints auf allen Signaturen; kein `import *`
- Keine Logik in `__init__.py` (nur Registrierung/Re-Export)

---

## Session-Workflow

1. `tasks/state.md` lesen — aktueller Stand, offene Bugs, Addon-Status
2. `tasks/lessons.md` — nur ✓-Einträge lesen
3. Plan in `tasks/todo.md` — bei 3+ Schritten oder Architekturentscheidungen
   - Unklare Machbarkeit: **Benutzer fragen** → Spike Solution oder Anforderungen anpassen
   - Breaking Refactoring: **Mikado Method** — revertieren, Abhängigkeiten aufzeichnen, Blätter zuerst
4. Implementieren → abhaken → Review-Abschnitt in `todo.md` ergänzen
5. Regressions prüfen
6. `CHANGELOG.md` aktualisieren — neue Einträge unter `[Unreleased]` mit Added/Changed/Fixed/Removed
7. `tasks/state.md` aktualisieren (Version, letzte Phase, Addon-Status, offene Bugs)
8. Korrekturen → sofort in `tasks/lessons.md` festhalten
9. Commit-Nachricht ausgeben (Conventional Commits)
