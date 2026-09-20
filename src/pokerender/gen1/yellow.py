"""Generation 1 Yellow renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Yellow."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Yellow contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokeyellow: Path) -> RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError
