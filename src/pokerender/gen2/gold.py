"""Generation 2 Gold renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Gold."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Gold contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokegold: Path) -> RenderedSprite:
    """Render one Gold sprite."""
    raise NotImplementedError
