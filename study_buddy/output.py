"""Rich Console-Singletons für User-Output und Fehlerausgabe."""

import shutil

from rich.console import Console

# Breite einmalig beim Start erfassen — pynput/sounddevice können die Windows-Konsole
# mid-Session auf falsche Werte setzen; mindestens 80 Spalten erzwingen.
_width = max(80, shutil.get_terminal_size((120, 24)).columns)

console = Console(width=_width)
err_console = Console(stderr=True, width=_width)
