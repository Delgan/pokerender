"""Generation 2 Silver renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Silver."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Silver contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokegold: Path) -> RenderedSprite:
    """Render one Silver sprite."""
    raise NotImplementedError
