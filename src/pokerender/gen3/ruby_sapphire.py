"""Generation 3 Ruby/Sapphire renderer."""

from pathlib import Path

from .._rendering import require_supported
from ..catalog import Pokemon


def categories():
    """Return the categories supported by Ruby/Sapphire."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Ruby/Sapphire contains the requested sprite."""
    return (
        pokemon.generation <= 3
        and category in categories()
        and pokemon.slug not in ("deoxys-defense", "deoxys-attack", "deoxys-speed")
    )


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokeruby: Path) -> None:
    """Render one Ruby/Sapphire sprite."""
    print(f"/gen3/ruby-sapphire/{category}/{pokemon.slug}")
