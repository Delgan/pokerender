"""Display the embedded Pokémon catalog."""

from rich.console import Console
from rich.text import Text

from .catalog import Pokemon


def show_catalog(catalog: list[Pokemon], console: Console) -> None:
    """Display each Pokémon's Pokédex number, generation, slug, and informational tags."""
    alias_slugs = {"unown-a", "deoxys-normal"}
    for pokemon in catalog:
        line = Text()
        line.append(f"gen{pokemon.generation} ", style="yellow")
        line.append(f"#{pokemon.dex_number:03} ", style="cyan")
        line.append(pokemon.slug, style="bold white")
        if pokemon.slug in alias_slugs:
            line.append(" [alias]", style="magenta")
        elif pokemon.variant:
            line.append(" [form]", style="magenta")
        console.print(line)
