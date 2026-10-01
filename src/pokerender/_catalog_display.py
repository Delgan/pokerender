"""Display the available asset catalogs."""

from rich.console import Console
from rich.text import Text

from .catalog import Catalog


def show_catalog(catalog: Catalog, console: Console) -> None:
    """Display each asset family's slug entries."""
    for pokemon in catalog.pokemon:
        line = Text()
        line.append("pokemon ", style="bright_red")
        line.append(pokemon.slug, style="bold white")
        console.print(line)
    for trainer in catalog.trainers:
        line = Text()
        line.append("trainer ", style="bright_magenta")
        line.append(trainer.slug, style="bold white")
        console.print(line)
