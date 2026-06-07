"""Click-Command `check-audio` — Mikrofon-Diagnose und Pegel-Test."""

import queue as _queue

import numpy as np
import sounddevice as sd
import click
from rich.table import Table, box

from study_buddy.audio.stt import _find_input_device, find_output_device
from study_buddy.output import console, err_console

_DURATION = 3.0
_CHUNK_S = 0.5
_SAMPLE_RATE = 16_000
_MUTED_DBFS = -60.0
_WEAK_DBFS = -40.0


@click.command("check-audio")
@click.option("--audio-device", default=None, help="Name (Teilstring) oder Index des Mikrofons")
def check_audio_command(audio_device: str | None) -> None:
    """Mikrofone auflisten, Pegel messen und auf Stummschaltung prüfen."""
    _list_input_devices()

    try:
        idx, name = _find_input_device(audio_device)
    except RuntimeError as exc:
        raise click.ClickException(str(exc)) from exc

    out = find_output_device()

    info = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    info.add_column(style="dim")
    info.add_column()
    info.add_row("Aktives Mikrofon:", f"[{idx}] {name}")
    info.add_row(
        "Ausgabe:",
        out if out else "[yellow]⚠ kein Ausgabegerät gefunden[/yellow]",
    )
    console.print(info)

    console.print(f"\n[dim]Pegel-Test ({_DURATION:.0f} s) — bitte laut sprechen...[/dim]")
    peaks = _record_peaks(idx)

    max_peak = max(peaks)
    console.print()
    if max_peak < _MUTED_DBFS:
        err_console.print(f"[red]⚠ Kein Signal (max {max_peak:.0f} dBFS) — Mikrofon stummgeschaltet?[/red]")
        err_console.print("[dim]Prüfe: Windows → Soundeinstellungen → Aufnahme-Geräte → Mikrofon nicht stumm, Lautstärke > 0[/dim]")
    elif max_peak < _WEAK_DBFS:
        console.print(f"[yellow]⚠ Signal sehr schwach (max {max_peak:.0f} dBFS) — Mikrofon-Lautstärke erhöhen[/yellow]")
    else:
        console.print(f"[green]✓ Signal erkannt (max {max_peak:.0f} dBFS)[/green]")


def _record_peaks(device_idx: int) -> list[float]:
    """Kurzaufnahme via Callback, Peak-dBFS je CHUNK_S-Block zurückgeben."""
    chunk_samples = int(_SAMPLE_RATE * _CHUNK_S)
    n_chunks = int(_DURATION / _CHUNK_S)
    chunk_q: _queue.Queue[np.ndarray] = _queue.Queue()

    def _cb(indata: np.ndarray, _f: int, _t: object, _s: object) -> None:
        chunk_q.put(indata.copy())

    peaks: list[float] = []
    with sd.InputStream(
        device=device_idx,
        samplerate=_SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=chunk_samples,
        callback=_cb,
    ):
        for _ in range(n_chunks):
            data = chunk_q.get(timeout=_CHUNK_S + 1.0)
            peak = float(np.max(np.abs(data)))
            dbfs = float(20 * np.log10(peak + 1e-9))
            peaks.append(dbfs)
            console.print(f"  {_level_bar(peak)} {dbfs:+.1f} dBFS", highlight=False)

    return peaks


def _level_bar(peak: float, width: int = 24) -> str:
    filled = round(min(peak, 1.0) * width)
    if peak > 0.05:
        color = "green"
    elif peak > 0.005:
        color = "yellow"
    else:
        color = "red"
    return f"[{color}]{'█' * filled}{'░' * (width - filled)}[/{color}]"


def _list_input_devices() -> None:
    """Alle verfügbaren Eingabegeräte tabellarisch auflisten."""
    hostapis = sd.query_hostapis()
    wdm_ks_idx = next((i for i, h in enumerate(hostapis) if "WDM-KS" in h["name"]), -1)
    ds_idx = next((i for i, h in enumerate(hostapis) if "DirectSound" in h["name"]), -1)
    low_prio = {wdm_ks_idx, ds_idx} - {-1}
    table = Table(box=box.SIMPLE, title="Verfügbare Mikrofone")
    table.add_column("Index", justify="right", style="dim")
    table.add_column("Name")
    table.add_column("Host-API", style="dim")
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            api_name = hostapis[dev["hostapi"]]["name"]
            if dev["hostapi"] in low_prio:
                table.add_row(str(i), f"[dim]{dev['name']}[/dim]", f"[red]{api_name} (eingeschränkt)[/red]")
            else:
                table.add_row(str(i), dev["name"], api_name)
    console.print(table)


@click.command("list-audio")
def list_audio_command() -> None:
    """Verfügbare Audio-Geräte auflisten (Eingabe und Ausgabe)."""
    _list_input_devices()
    _list_output_devices()


def _list_output_devices() -> None:
    """Alle verfügbaren Ausgabegeräte tabellarisch auflisten."""
    hostapis = sd.query_hostapis()
    table = Table(box=box.SIMPLE, title="Verfügbare Ausgabegeräte")
    table.add_column("Index", justify="right", style="dim")
    table.add_column("Name")
    table.add_column("Host-API", style="dim")
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_output_channels"] > 0:
            api_name = hostapis[dev["hostapi"]]["name"]
            table.add_row(str(i), dev["name"], api_name)
    console.print(table)


@click.command("list-tts-speakers")
@click.option("--lang", default="de_DE", show_default=True, help="Sprachfilter, z. B. 'de_DE' oder 'en_US'. Leer lassen für alle.")
@click.option("--all", "show_all", is_flag=True, default=False, help="Alle Sprachen anzeigen")
def list_tts_speakers_command(lang: str, show_all: bool) -> None:
    """Verfügbare Piper-Stimmen auflisten (erfordert Internetverbindung beim ersten Abruf)."""
    from study_buddy.audio.tts import list_voices

    prefix = "" if show_all else lang
    try:
        voices = list_voices(lang_prefix=prefix)
    except Exception as exc:
        raise click.ClickException(f"Stimmliste konnte nicht geladen werden: {exc}") from exc

    title = f"Piper-Stimmen ({len(voices)})" + ("" if show_all else f" — Filter: {lang}")
    table = Table(box=box.SIMPLE, title=title)
    table.add_column("Stimme")
    for name in voices:
        table.add_row(name)
    console.print(table)
    console.print("[dim]Verwendung: studybuddy study <datei> --tts-voice <stimme>[/dim]")
