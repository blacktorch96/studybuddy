# CLI-Konventionen (Click + Rich)

## Architektur
- Einstiegspunkt: `main`-Group in `cli.py` — keine globale Click-Instanz
- Commands in `commands/<name>.py` gruppieren; je Command-Gruppe eine Datei
- Business-Logik in `services/` — nie direkt in Command-Funktionen
- Shared State über Click-Context-Objekt (`@click.pass_obj`), nie über globale Variablen
- `console = Console()` als Singleton in `output.py`; Fehlerausgabe via `Console(stderr=True)`

## Konfiguration — Layered Priority

Aufsteigende Priorität (spätere überschreibt frühere):

```
Defaults → ~/.config/<app>/config.toml → Env-Variablen → CLI-Flags
```

- `auto_envvar_prefix="APPNAME"` auf der Main-Group aktiviert automatisches Env-Mapping
- Config-Datei mit `tomllib` (≥ 3.11) oder `tomli` lesen; Pfad via `click.get_app_dir()`
- Secrets ausschließlich über Env-Variablen oder `click.option(hide_input=True)` — nie in Config-Datei

## Click-Konventionen
- `@click.group(invoke_without_command=True)` auf Main-Group — zeigt `--help` statt Fehler wenn kein Subcommand
- Optionen bevorzugen gegenüber Argumenten — leserlicher, erweiterbar, dokumentierbar
- `--dry-run`-Flag bei allen destruktiven Operationen
- `--quiet` / `--verbose` auf Main-Group: `-q` unterdrückt alles außer Fehlern; `-v` aktiviert `logging.DEBUG`
- `--output [table|json|csv]` bei datenliefernden Commands — Machines lesen JSON, Menschen Tabellen
- `standalone_mode=False` bei programmatischen Tests mit `CliRunner`
- `ctx.ensure_object(dict)` in der Main-Group — sonst ist `ctx.obj` in Sub-Commands `None`

## Exit-Codes (Unix-Konvention)
| Code | Bedeutung |
|---|---|
| `0` | Erfolg |
| `1` | Applikationsfehler (Business-Logik, externe Systeme) |
| `2` | Falsche Nutzung — Click setzt das automatisch bei fehlenden Argumenten |

`click.ClickException(message)` → Exit 1, formatierte Meldung, kein Stacktrace.
`click.Abort()` → sauberes `Ctrl+C`-Handling mit "Abgebrochen." statt Stacktrace.

## Rich-Konventionen
- `console.print()` überall — nie `print()` oder `click.echo()` mischen
- Fehler: `err_console.print("[red]Fehler:[/red] ...")` auf `stderr`
- Tabellen: `Table(box=box.SIMPLE)` für kompakte Ausgabe
- Fortschritt: `with Progress() as p` als Context-Manager — sonst bleibt Anzeige bei Exceptions stehen
- Bestätigungen: `Confirm.ask()` statt eigenem Input-Handling
- `Panel` nur für wichtige Zusammenfassungen — sparsam einsetzen
- `NO_COLOR`-Env-Variable wird von Rich automatisch respektiert — `force_terminal=True` nur in Tests

## Logging vs. Rich
Rich ist für User-Output. Pythons `logging` ist für Diagnose und Debug. Nicht vermischen.

```python
# output.py
console = Console()
err_console = Console(stderr=True)

# cli.py
@click.option("-v", "--verbose", is_flag=True)
def main(verbose: bool) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.WARNING)
```

## Unix-Prinzipien
- Stdin lesen wenn `-` als Dateiargument übergeben wird: `click.open_file("-", "r")`
- Stdout pipelinefähig halten: keine dekorativen Ausgaben auf stdout wenn `--output json`
- Strukturierte Ausgabe (`--output json`) ist maschinenlesbar und skriptierbar

## Installation via pyproject.toml
```toml
[project.scripts]
myapp = "myapp.cli:main"
```

## Fehlerbehandlung
- `click.ClickException(message)` für erwartete Fehler — Exit 1, lesbarer Text, kein Stacktrace
- Services werfen eigene Exception-Klassen; Commands wrappen in `ClickException`
- `click.Abort()` für `Ctrl+C` in interaktiven Prompts
- `--verbose` zeigt `logging.DEBUG`-Output; ohne Flag bleibt Debug-Output verborgen

## Migrationen & Versionierung
- Version in `pyproject.toml`; gelesen via `importlib.metadata.version()`
- `@click.version_option()` auf der Main-Group
- Patch-Bump in `pyproject.toml` nach jeder Änderung
- `CHANGELOG.md`: neue Einträge unter `[Unreleased]`; bei Bump umbenennen

---

## Bekannte Fallstricke

**Click**
- `@click.pass_obj` gibt `ctx.obj` — `@click.pass_context` gibt den vollen `ctx`; ersteren bevorzugen
- `@click.option`-Dekoratoren: Reihenfolge in Funktionssignatur ist **umgekehrt** zur Dekorator-Reihenfolge
- `CliRunner` isoliert stdin/stdout — `sys.stdin` direkt lesen schlägt fehl; `input=`-Parameter nutzen
- `CliRunner(mix_stderr=False)` für isolierte Ausgabe-Tests — Standard für Commands mit `err_console`
- `invoke_without_command=True` vergessen → `myapp` ohne Subcommand gibt Fehler statt `--help`

**Rich**
- `Console()` nicht pro Ausgabe neu instanziieren — Live-Rendering und Paging brechen
- `Table`-Objekte nicht wiederverwenden — nach `console.print(table)` ist das Objekt verbraucht
- `Progress` ohne Context-Manager → Fortschrittsanzeige bleibt bei Exceptions stehen
- Rich in CI/Pipes ohne TTY: keine `force_terminal=True` in Produktion — `NO_COLOR` respektieren

**Konfiguration**
- `auto_envvar_prefix` wandelt `-` in `_` um: `--my-option` → `APPNAME_MY_OPTION`
- `tomllib` ist ab Python 3.11 built-in; für ältere Versionen `tomli` als Abhängigkeit
