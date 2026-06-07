"""Session-Loop: Fragen stellen, Antworten entgegennehmen, Fortschritt aktualisieren."""

import concurrent.futures
import random
from collections.abc import Callable
from difflib import get_close_matches
from pathlib import Path

from rich.panel import Panel
from rich.table import Table, box

from study_buddy.models.domain import Confidence, SessionState, Topic
from study_buddy.output import console, err_console
from study_buddy.services.llm_service import LLMService
from study_buddy.services.progress_service import load_progress, save_progress, weak_topics
from study_buddy.services.text_loader import load_topics

_SIGNAL_QUIT = {"beenden", "stop", "quit", "exit", "q"}
_SIGNAL_HINT = {"hinweis", "hint", "hilfe", "ich weiß es nicht", "ich weiss es nicht"}
_SIGNAL_REPEAT = {"nochmal", "noch mal", "wiederholen", "wiederhole", "nocheinmal", "noch einmal"}
_PUNCT = str.maketrans("", "", ".,!?;:")
_DIFFICULTY_LABEL = {1: "Verständnis", 2: "Anwendung", 3: "Transfer"}
_FUZZY_CUTOFF = 0.82  # SequenceMatcher-Schwelle: "beendet" ≈ "beenden" → 0.857 ✓


def _matches_quit(lower: str) -> bool:
    """Prüft ob die Antwort einem Beenden-Signal entspricht — inkl. Whisper-Tippfehler."""
    if lower in _SIGNAL_QUIT:
        return True
    return any(
        get_close_matches(word, _SIGNAL_QUIT, n=1, cutoff=_FUZZY_CUTOFF)
        for word in lower.split()
        if len(word) >= 4
    )


class SessionService:
    """Orchestriert eine Lernsession (Text- oder Audio-Modus)."""

    def __init__(
        self,
        lerntext_path: Path,
        llm: LLMService,
        input_fn: Callable[[str | None], str] | None = None,
        speak_fn: Callable[[str], None] | None = None,
    ) -> None:
        self._path = lerntext_path
        self._llm = llm
        self._input_fn: Callable[[str | None], str] = input_fn or _read_input
        self._speak_fn: Callable[[str], None] = speak_fn or (lambda _: None)

    def run(self) -> None:
        """Session starten und bis zum Beenden-Signal laufen lassen."""
        topics = load_topics(self._path)
        if not topics:
            raise RuntimeError(f"Keine Topics in {self._path} gefunden.")

        load_progress(topics, self._path)
        state = SessionState(topics=topics)

        self._greet(topics)

        try:
            self._loop(state)
        except KeyboardInterrupt:
            console.print("\n[yellow]Session unterbrochen.[/yellow]")

        save_progress(state.topics, self._path)
        self._summarize(state)

    def _loop(self, state: SessionState) -> None:
        """Hauptschleife mit Prefetch: nächste Frage wird im Hintergrund generiert.

        Zeitlinie pro Iteration:
        Frage anzeigen → [Prefetch startet] → User antwortet → Evaluate → Feedback
                                                                          ↑ Prefetch fertig
        """
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        prefetch: concurrent.futures.Future | None = None
        prefetch_topic: Topic | None = None

        try:
            while True:
                if prefetch is not None:
                    topic = prefetch_topic
                    question = prefetch.result()
                    prefetch = None
                else:
                    topic = _pick_topic(state.topics)
                    question = self._llm.generate_question(topic, state.asked_questions, state.difficulty)

                state.asked_questions.append(question.text)
                label = _DIFFICULTY_LABEL[state.difficulty]
                console.print(f"\n[bold cyan]Frage[/bold cyan] [dim](Stufe {state.difficulty} – {label}):[/dim] {question.text}")
                console.print("[dim](Einfach sprechen | 'hinweis' | 'nochmal' | 'beenden' / Q/Esc)[/dim]")
                self._speak_fn(question.text)

                prefetch_topic = _pick_topic(state.topics)
                prefetch = executor.submit(
                    self._llm.generate_question,
                    prefetch_topic,
                    list(state.asked_questions),
                    state.difficulty,
                )

                quit_requested = False
                answer = ""
                while True:
                    answer = self._get_answer(topic.content)
                    lower = answer.strip().lower().translate(_PUNCT)
                    if _matches_quit(lower):
                        quit_requested = True
                        break
                    if lower in _SIGNAL_REPEAT:
                        console.print(f"[dim]Frage:[/dim] {question.text}")
                        self._speak_fn(question.text)
                        continue
                    if lower in _SIGNAL_HINT:
                        hint = self._llm.generate_hint(topic, question)
                        console.print(f"[yellow]Hinweis:[/yellow] {hint}")
                        self._speak_fn(hint)
                        continue
                    break

                if quit_requested:
                    break

                result = self._llm.evaluate_answer(topic, question, answer)
                topic.confidence = result.confidence
                state.record(result)
                prev_difficulty = state.difficulty
                state.adjust_difficulty(result.confidence)

                _show_feedback(result.confidence, result.feedback)
                self._speak_fn(result.feedback)

                if state.difficulty != prev_difficulty:
                    prefetch = None  # Vorberechnete Frage hatte falsche Schwierigkeit
                    prefetch_topic = None
                    label = _DIFFICULTY_LABEL[state.difficulty]
                    direction = "↑" if state.difficulty > prev_difficulty else "↓"
                    console.print(f"[dim]{direction} Schwierigkeit jetzt: Stufe {state.difficulty} – {label}[/dim]")
        finally:
            executor.shutdown(wait=False)

    def _get_answer(self, context: str | None = None) -> str:
        """Eingabe holen; bei leerem Ergebnis Hinweis ausgeben und wiederholen."""
        while True:
            answer = self._input_fn(context)
            if answer.strip():
                return answer
            console.print("[dim]Kein Text erkannt — bitte nochmal sprechen.[/dim]")

    def _greet(self, topics: list[Topic]) -> None:
        """Begrüßung mit Hinweis auf schwache Themen."""
        weak = weak_topics(topics)
        console.print(Panel(
            f"[bold]Study Buddy[/bold] — {self._path.name}\n"
            f"{len(topics)} Topics geladen.",
            style="blue",
        ))
        if weak:
            names = ", ".join(t.title for t in weak[:5])
            console.print(f"[yellow]Schwache Themen aus letzter Session:[/yellow] {names}")

    def _summarize(self, state: SessionState) -> None:
        """Session-Zusammenfassung als Rich-Tabelle ausgeben und sprechen."""
        if state.total == 0:
            console.print("[dim]Keine Fragen beantwortet.[/dim]")
            return

        table = Table(box=box.SIMPLE, title="Session-Zusammenfassung")
        table.add_column("Kategorie")
        table.add_column("Anzahl", justify="right")
        table.add_row("[green]Richtig[/green]", str(state.correct_count))
        table.add_row("[yellow]Unsicher[/yellow]", str(state.uncertain_count))
        table.add_row("[red]Falsch[/red]", str(state.wrong_count))
        table.add_row("Gesamt", str(state.total))
        table.add_row("Erreichte Schwierigkeit", _DIFFICULTY_LABEL[state.difficulty])
        console.print(table)

        still_weak = weak_topics(state.topics)
        if still_weak:
            names = ", ".join(t.title for t in still_weak)
            console.print(f"[yellow]Noch offen:[/yellow] {names}")
            spoken = (
                f"Session abgeschlossen. {state.total} Fragen, {state.correct_count} richtig. "
                f"Noch nicht sicher: {names}."
            )
        else:
            console.print("[green]Alle Themen sicher![/green]")
            spoken = f"Sehr gut! Alle Themen sicher. {state.total} Fragen, {state.correct_count} richtig."

        self._speak_fn(spoken)


def _pick_topic(topics: list[Topic]) -> Topic:
    """Gewichtet zufällig ein Topic auswählen."""
    weights = [t.weight for t in topics]
    return random.choices(topics, weights=weights, k=1)[0]


def _read_input(context: str | None = None) -> str:  # noqa: ARG001
    """Tastatureingabe lesen."""
    try:
        return input("> ").strip()
    except EOFError:
        return "beenden"


def _show_feedback(confidence: Confidence, feedback: str) -> None:
    """Farbiges Feedback ausgeben."""
    color = {"richtig": "green", "unsicher": "yellow", "falsch": "red"}[confidence.value]
    label = confidence.value.capitalize()
    console.print(f"[{color}]{label}:[/{color}] {feedback}")
