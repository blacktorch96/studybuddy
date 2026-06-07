"""Lerntext aus Markdown- oder Textdateien laden und in Topics aufteilen."""

import re
from pathlib import Path

from study_buddy.models.domain import Topic


def load_topics(path: Path) -> list[Topic]:
    """Datei laden und anhand von Überschriften in Topics aufteilen.

    Markdown-Überschriften (# / ##) werden als Topic-Titel verwendet.
    Plaintext-Dateien ohne Überschriften werden als ein einzelnes Topic behandelt.
    """
    text = path.read_text(encoding="utf-8")
    topics = _split_by_headings(text)
    if not topics:
        topics = [Topic(title=path.stem, content=text.strip())]
    return [t for t in topics if t.content.strip()]


def _split_by_headings(text: str) -> list[Topic]:
    """Text anhand von Markdown-Überschriften (# oder ##) aufteilen."""
    pattern = re.compile(r"^#{1,2}\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    if not matches:
        return []

    topics: list[Topic] = []
    for i, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        topics.append(Topic(title=title, content=content))
    return topics
