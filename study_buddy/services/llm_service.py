"""Ollama-Client: Fragen generieren und Nutzerantworten bewerten."""

import json
import logging
import time

import httpx

from study_buddy.models.domain import AnswerResult, Confidence, Question, Topic
from study_buddy.output import console

logger = logging.getLogger(__name__)

_MAX_CONTENT_CHARS = 600  # Längere Abschnitte werden gekürzt

_DIFFICULTY_HINT: dict[int, str] = {
    1: "Stufe 1 – Verständnis: Stelle eine direkte Frage zu Fakten, Definitionen oder Kernaussagen aus dem Text.",
    2: "Stufe 2 – Anwendung: Stelle eine Frage, die Zusammenhänge erklärt oder Konzepte miteinander verknüpft.",
    3: "Stufe 3 – Transfer: Stelle eine anspruchsvolle Frage mit Vergleichen, kritischem Denken oder Übertragung auf neue Situationen.",
}

_QUESTION_PROMPT = """\
Du bist ein motivierender Lerncoach. Basierend auf dem folgenden Abschnitt aus einem \
Lerntext stelle genau eine Frage auf Deutsch, die das Verständnis des Lernenden prüft. \
Sprich den Lernenden direkt mit "du" an.

{difficulty_hint}

Abschnitt "{title}":
{content}

Bereits gestellte Fragen in dieser Session (nicht wiederholen):
{asked}

Antworte NUR mit der Frage, ohne Präambel oder Erklärung.
"""

_HINT_PROMPT = """\
Du bist ein motivierender Lerncoach. Der Lernende kommt bei der folgenden Frage \
nicht weiter und bittet um einen Hinweis. Gib eine kurze, ermutigende Erklärung \
(2-3 Sätze), die hilft, die Antwort selbst zu finden — ohne sie direkt zu verraten. \
Sprich den Lernenden mit "du" an.

Lerntext-Abschnitt "{title}":
{content}

Frage: {question}

Antworte NUR mit dem Hinweis, ohne Präambel oder Erklärung.
"""

_EVAL_PROMPT = """\
Du bist ein motivierender Lerncoach. Bewerte die folgende Antwort anhand des Lerntexts. \
Sprich den Lernenden direkt mit "du" an und formuliere dein Feedback ermutigend.

Lerntext-Abschnitt "{title}":
{content}

Frage: {question}
Antwort des Lernenden: {answer}

Wichtig: Die Antwort wurde per Spracherkennung transkribiert und kann phonetisch \
ähnliche Fehler enthalten (zum Beispiel "Glückhose" statt "Glukose", "Chlorophyll" als \
"Klorofill"). Bewerte das fachliche Verständnis, nicht die exakte Schreibweise. \
Phonetisch ähnliche Begriffe gelten als korrekt erkannt.

Antworte ausschließlich als JSON mit diesen zwei Feldern:
- "bewertung": eines von ["richtig", "unsicher", "falsch"]
- "feedback": kurze, ermutigende Erklärung auf Deutsch (max. 3 Sätze); bei richtiger \
Antwort kurzes Lob mit positivem Abschluss

Beispiel: {{"bewertung": "falsch", "feedback": "..."}}
"""


class LLMService:
    """Kommunikation mit einem lokalen Ollama-Modell."""

    def __init__(self, model: str = "gemma4:12b", base_url: str = "http://localhost:11434") -> None:
        self._model = model
        self._url = f"{base_url}/api/generate"

    def warmup(self) -> None:
        """Modell in Ollama vorladen — verhindert Kalt-Start-Verzögerung bei erster Frage."""
        self._warmup()

    def generate_question(self, topic: Topic, asked: list[str], difficulty: int = 1) -> Question:
        """Eine neue Frage für das Topic generieren, Wiederholungen vermeiden."""
        asked_text = "\n".join(f"- {q}" for q in asked) if asked else "Keine"
        prompt = _QUESTION_PROMPT.format(
            difficulty_hint=_DIFFICULTY_HINT.get(difficulty, _DIFFICULTY_HINT[1]),
            title=topic.title,
            content=_truncate(topic.content),
            asked=asked_text,
        )
        text = self._complete(prompt).strip()
        difficulty_label = {1: "Verständnis", 2: "Anwendung", 3: "Transfer"}.get(difficulty, "Verständnis")
        return Question(topic_title=topic.title, text=text, difficulty=difficulty_label)

    def generate_hint(self, topic: Topic, question: Question) -> str:
        """Einen ermutigenden Hinweis zur Frage generieren, ohne die Antwort zu verraten."""
        prompt = _HINT_PROMPT.format(
            title=topic.title,
            content=_truncate(topic.content),
            question=question.text,
        )
        return self._complete(prompt).strip()

    def evaluate_answer(self, topic: Topic, question: Question, answer: str) -> AnswerResult:
        """Nutzerantwort bewerten und Feedback generieren."""
        prompt = _EVAL_PROMPT.format(
            title=topic.title,
            content=_truncate(topic.content),
            question=question.text,
            answer=answer,
        )
        raw = self._complete(prompt).strip()
        return _parse_eval(raw)

    def _warmup(self) -> None:
        """Leerer Request damit Ollama das Modell in den Speicher lädt."""
        try:
            t0 = time.perf_counter()
            httpx.post(
                self._url,
                json={"model": self._model, "prompt": "", "stream": False, "num_predict": 1},
                timeout=60.0,
            )
            logger.debug("Modell-Warmup: %.1f s", time.perf_counter() - t0)
        except httpx.HTTPError:
            pass  # Fehler beim Warmup sind nicht kritisch

    def _complete(self, prompt: str) -> str:
        """Einzelner synchroner Ollama-Request (kein Streaming)."""
        logger.debug("LLM Prompt (%s):\n%s", self._model, prompt)
        payload = {"model": self._model, "prompt": prompt, "stream": False}
        try:
            t0 = time.perf_counter()
            response = httpx.post(self._url, json=payload, timeout=180.0)
            elapsed = time.perf_counter() - t0
            response.raise_for_status()
            result = response.json()["response"]
            console.print(f"[dim]LLM: {elapsed:.1f} s[/dim]")
            logger.debug("LLM Antwort: %s", result)
            return result
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Ollama nicht erreichbar: {exc}") from exc


def _truncate(text: str) -> str:
    """Lerntext-Abschnitt auf _MAX_CONTENT_CHARS kürzen."""
    if len(text) <= _MAX_CONTENT_CHARS:
        return text
    return text[:_MAX_CONTENT_CHARS] + " […]"


def _parse_eval(raw: str) -> AnswerResult:
    """JSON-Antwort des LLM parsen; bei Fehler auf 'unsicher' fallen."""
    try:
        # JSON kann in Markdown-Codeblock eingebettet sein
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        confidence = Confidence(data["bewertung"])
        feedback = data["feedback"]
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        logger.warning("LLM-Antwort konnte nicht geparst werden: %s", exc)
        confidence = Confidence.UNCERTAIN
        feedback = raw
    return AnswerResult(confidence=confidence, feedback=feedback)
