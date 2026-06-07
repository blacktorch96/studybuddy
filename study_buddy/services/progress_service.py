"""Lernfortschritt persistent als JSON speichern und laden."""

import json
from pathlib import Path

from study_buddy.models.domain import Confidence, Topic


def progress_path(lerntext_path: Path) -> Path:
    """Pfad zur Fortschrittsdatei neben dem Lerntext."""
    return lerntext_path.with_suffix(".progress.json")


def load_progress(topics: list[Topic], lerntext_path: Path) -> None:
    """Gespeicherte Konfidenzwerte in die Topic-Liste einlesen (in-place)."""
    path = progress_path(lerntext_path)
    if not path.exists():
        return
    data: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    for topic in topics:
        if topic.title in data:
            try:
                topic.confidence = Confidence(data[topic.title])
            except ValueError:
                pass


def save_progress(topics: list[Topic], lerntext_path: Path) -> None:
    """Aktuelle Konfidenzwerte in die JSON-Datei schreiben."""
    path = progress_path(lerntext_path)
    data = {t.title: t.confidence.value for t in topics}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def weak_topics(topics: list[Topic]) -> list[Topic]:
    """Topics mit Konfidenz 'falsch' oder 'unsicher' zurückgeben."""
    return [t for t in topics if t.confidence != Confidence.CORRECT]
