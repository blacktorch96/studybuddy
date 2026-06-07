"""Domain-Modelle für Study Buddy."""

from dataclasses import dataclass, field
from enum import Enum


class Confidence(str, Enum):
    """Konfidenzniveau eines Themas aus Nutzersicht."""

    CORRECT = "richtig"
    UNCERTAIN = "unsicher"
    WRONG = "falsch"


@dataclass
class Topic:
    """Ein Themenabschnitt aus dem Lerntext."""

    title: str
    content: str
    confidence: Confidence = Confidence.UNCERTAIN

    @property
    def weight(self) -> int:
        """Höheres Gewicht = häufiger abfragen."""
        return {
            Confidence.CORRECT: 1,
            Confidence.UNCERTAIN: 3,
            Confidence.WRONG: 5,
        }[self.confidence]


@dataclass
class Question:
    """Eine vom LLM generierte Frage."""

    topic_title: str
    text: str
    difficulty: str = "Verständnis"


@dataclass
class AnswerResult:
    """Bewertungsergebnis einer Nutzerantwort."""

    confidence: Confidence
    feedback: str


@dataclass
class SessionState:
    """Zustand der laufenden Lernsession."""

    topics: list[Topic]
    asked_questions: list[str] = field(default_factory=list)
    correct_count: int = 0
    uncertain_count: int = 0
    wrong_count: int = 0
    difficulty: int = 1  # 1 = Verständnis, 2 = Anwendung, 3 = Transfer
    recent_results: list[Confidence] = field(default_factory=list)

    def record(self, result: AnswerResult) -> None:
        """Statistik aktualisieren."""
        if result.confidence == Confidence.CORRECT:
            self.correct_count += 1
        elif result.confidence == Confidence.UNCERTAIN:
            self.uncertain_count += 1
        else:
            self.wrong_count += 1

    def adjust_difficulty(self, result: Confidence) -> None:
        """Schwierigkeit nach Antwort anpassen.

        3× richtig hintereinander → Stufe erhöhen; falsch → Stufe senken.
        """
        self.recent_results.append(result)
        if len(self.recent_results) >= 3 and all(r == Confidence.CORRECT for r in self.recent_results[-3:]):
            self.difficulty = min(3, self.difficulty + 1)
            self.recent_results.clear()
        elif result == Confidence.WRONG:
            self.difficulty = max(1, self.difficulty - 1)
            self.recent_results.clear()

    @property
    def total(self) -> int:
        return self.correct_count + self.uncertain_count + self.wrong_count
