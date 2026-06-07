"""Click-Command `study` — Lernsession starten."""

from pathlib import Path

import click

from study_buddy.output import console, err_console
from study_buddy.services.llm_service import LLMService
from study_buddy.services.session_service import SessionService


@click.command("study")
@click.argument("lerntext", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--model", default="gemma4:12b", show_default=True, help="Ollama-Modell")
@click.option("--ollama-url", default="http://localhost:11434", show_default=True, help="Ollama-Base-URL")
@click.option("--text-mode", is_flag=True, default=False, help="Tastatureingabe statt Mikrofon")
@click.option("--whisper-model", default="base", show_default=True, help="Whisper-Modellgröße (tiny/base/small/medium/large)")
@click.option("--whisper-device", default="cuda", show_default=True, help="Whisper-Device (cuda/cpu)")
@click.pass_obj
def study_command(
    obj: dict,
    lerntext: Path,
    model: str,
    ollama_url: str,
    text_mode: bool,
    whisper_model: str,
    whisper_device: str,
) -> None:
    """Lernsession mit LERNTEXT starten."""
    input_fn = None

    if not text_mode:
        from study_buddy.audio.stt import FasterWhisperSTT
        compute_type = "int8_float16" if whisper_device == "cuda" else "int8"
        stt = FasterWhisperSTT(
            model_size=whisper_model,
            device=whisper_device,
            compute_type=compute_type,
        )
        input_fn = stt.record_and_transcribe
    else:
        console.print("[dim]Text-Modus aktiv.[/dim]")

    llm = LLMService(model=model, base_url=ollama_url)
    service = SessionService(lerntext_path=lerntext, llm=llm, input_fn=input_fn)

    try:
        service.run()
    except RuntimeError as exc:
        raise click.ClickException(str(exc)) from exc
