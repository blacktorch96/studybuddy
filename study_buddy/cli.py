"""Einstiegspunkt der Study Buddy CLI."""

import logging

import click
from rich.logging import RichHandler

from study_buddy.commands.audio import check_audio_command, list_audio_command, list_tts_speakers_command
from study_buddy.commands.session import study_command
from study_buddy.output import console


@click.group(invoke_without_command=True)
@click.option("-v", "--verbose", is_flag=True, help="Debug-Logging aktivieren")
@click.version_option(package_name="studybuddy")
@click.pass_context
def main(ctx: click.Context, verbose: bool) -> None:
    """Study Buddy — sprachbasiertes Lernwerkzeug."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    if verbose:
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(message)s",
            datefmt="[%X]",
            handlers=[RichHandler(console=console, rich_tracebacks=True, markup=False)],
        )
    else:
        logging.basicConfig(level=logging.WARNING)

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


main.add_command(study_command)
main.add_command(check_audio_command)
main.add_command(list_audio_command)
main.add_command(list_tts_speakers_command)
