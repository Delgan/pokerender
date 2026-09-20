"""Generation 3 Emerald renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Emerald."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Emerald contains the requested sprite."""
    return (
        pokemon.generation <= 3
        and category in categories()
        and pokemon.slug not in ("deoxys-defense", "deoxys-attack")
    )


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokeemerald: Path) -> RenderedSprite:
    """Render one Emerald sprite."""
    raise NotImplementedError
