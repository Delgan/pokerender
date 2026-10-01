"""Display the available asset catalogs."""

from rich.console import Console
from rich.text import Text

from .assets import AssetFamily
from .catalog import Catalog


def show_catalog(catalog: Catalog, console: Console) -> None:
    """Display each asset family's slug entries."""
    for pokemon in catalog.pokemon:
        line = Text()
        line.append(f"{AssetFamily.POKEMON} ", style="bright_red")
        line.append(pokemon.slug, style="bold white")
        console.print(line)
