"""Rich Console-Singletons für User-Output und Fehlerausgabe."""

from rich.console import Console

console = Console()
err_console = Console(stderr=True)
