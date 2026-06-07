"""Ollama-Client: Fragen generieren und Nutzerantworten bewerten."""

import json
import logging

import httpx

from study_buddy.models.domain import AnswerResult, Confidence, Question, Topic

logger = logging.getLogger(__name__)

_QUESTION_PROMPT = """\
Du bist ein Lerncoach. Basierend auf dem folgenden Abschnitt aus einem Lerntext \
stelle genau eine Frage auf Deutsch, die das Verständnis des Lernenden prüft.

Abschnitt "{title}":
{content}

Bereits gestellte Fragen in dieser Session (nicht wiederholen):
{asked}

Antworte NUR mit der Frage, ohne Präambel oder Erklärung.
"""

_EVAL_PROMPT = """\
Du bist ein Lerncoach. Bewerte die folgende Antwort anhand des Lerntexts.

Lerntext-Abschnitt "{title}":
{content}

Frage: {question}
Antwort des Lernenden: {answer}

Antworte ausschließlich als JSON mit diesen zwei Feldern:
- "bewertung": eines von ["richtig", "unsicher", "falsch"]
- "feedback": kurze Erklärung auf Deutsch (max. 3 Sätze); bei richtiger Antwort \
nur kurzes Lob

Beispiel: {{"bewertung": "falsch", "feedback": "..."}}
"""


class LLMService:
    """Kommunikation mit einem lokalen Ollama-Modell."""

    def __init__(self, model: str = "gemma4:12b", base_url: str = "http://localhost:11434") -> None:
        self._model = model
        self._url = f"{base_url}/api/generate"

    def generate_question(self, topic: Topic, asked: list[str]) -> Question:
        """Eine neue Frage für das Topic generieren, Wiederholungen vermeiden."""
        asked_text = "\n".join(f"- {q}" for q in asked) if asked else "Keine"
        prompt = _QUESTION_PROMPT.format(
            title=topic.title,
            content=topic.content,
            asked=asked_text,
        )
        text = self._complete(prompt).strip()
        return Question(topic_title=topic.title, text=text)

    def evaluate_answer(self, topic: Topic, question: Question, answer: str) -> AnswerResult:
        """Nutzerantwort bewerten und Feedback generieren."""
        prompt = _EVAL_PROMPT.format(
            title=topic.title,
            content=topic.content,
            question=question.text,
            answer=answer,
        )
        raw = self._complete(prompt).strip()
        return _parse_eval(raw)

    def _complete(self, prompt: str) -> str:
        """Einzelner synchroner Ollama-Request (kein Streaming)."""
        payload = {"model": self._model, "prompt": prompt, "stream": False}
        try:
            response = httpx.post(self._url, json=payload, timeout=180.0)
            response.raise_for_status()
            return response.json()["response"]
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Ollama nicht erreichbar: {exc}") from exc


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
