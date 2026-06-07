"""Click-Command `study` — Lernsession starten."""

from pathlib import Path

import click
from rich.table import Table, box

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
@click.option("--audio-device", default=None, help="Audio-Eingang: Name (Teilstring) oder Index, z. B. 'Jabra' oder '21'")
@click.option("--no-tts", is_flag=True, default=False, help="Sprachausgabe deaktivieren")
@click.option("--tts-speaker", default="Claribel Dervla", show_default=True, help="XTTS-Sprecher-Name")
@click.option("--tts-device", default="cuda", show_default=True, help="TTS-Device (cuda/cpu)")
@click.pass_obj
def study_command(
    obj: dict,
    lerntext: Path,
    model: str,
    ollama_url: str,
    text_mode: bool,
    whisper_model: str,
    whisper_device: str,
    audio_device: str | None,
    no_tts: bool,
    tts_speaker: str,
    tts_device: str,
) -> None:
    """Lernsession mit LERNTEXT starten."""
    input_fn = None
    speak_fn = None

    if not text_mode:
        from study_buddy.audio.stt import FasterWhisperSTT, find_output_device
        compute_type = "int8_float16" if whisper_device == "cuda" else "int8"
        try:
            stt = FasterWhisperSTT(
                model_size=whisper_model,
                device=whisper_device,
                compute_type=compute_type,
                audio_device=audio_device,
            )
        except RuntimeError as exc:
            raise click.ClickException(str(exc)) from exc

        if not no_tts:
            from study_buddy.audio.tts import CoquiTTS
            try:
                tts = CoquiTTS(speaker=tts_speaker, gpu=(tts_device == "cuda"))
                speak_fn = tts.speak
            except Exception as exc:
                err_console.print(f"[yellow]⚠ TTS-Initialisierung fehlgeschlagen: {exc}[/yellow]")
                err_console.print("[dim]Session läuft ohne Sprachausgabe weiter.[/dim]")

        output_name = find_output_device()
        _show_audio_info(stt.input_device_name, output_name, tts_speaker if speak_fn else None)
        input_fn = stt.record_and_transcribe
    else:
        console.print("[dim]Text-Modus aktiv — kein Audio.[/dim]")

    llm = LLMService(model=model, base_url=ollama_url)
    service = SessionService(lerntext_path=lerntext, llm=llm, input_fn=input_fn, speak_fn=speak_fn)

    try:
        service.run()
    except RuntimeError as exc:
        raise click.ClickException(str(exc)) from exc


def _show_audio_info(input_name: str, output_name: str | None, tts_speaker: str | None) -> None:
    """Audio-Gerätekonfiguration beim Start anzeigen, Warnung bei fehlendem Ausgang."""
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("Mikrofon:", input_name)
    if output_name:
        table.add_row("Ausgabe:", output_name)
    else:
        table.add_row("Ausgabe:", "[yellow]⚠ kein Ausgabegerät gefunden[/yellow]")
    if tts_speaker:
        table.add_row("TTS-Sprecher:", tts_speaker)
    else:
        table.add_row("TTS-Sprecher:", "[dim]deaktiviert[/dim]")
    console.print(table)
