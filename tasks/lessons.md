# Lessons Learned

<!-- Format: ✓ Lektion — Kontext -->
<!-- Nur ✓-Einträge werden beim Session-Start gelesen -->

✓ Dieses Projekt verwendet `uv` als Package-Manager — das `.venv`-Verzeichnis enthält kein `pip`-Binary. Pakete immer über `uv pip install` installieren, das Tool über `uv run studybuddy` starten.

✓ Der erste Ollama-Generate-Aufruf nach dem Start lädt das Modell in den VRAM und dauert deutlich länger als 60s. HTTP-Timeout auf 180s setzen; danach antwortet das Modell schnell.
