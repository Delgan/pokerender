"""Generation 1 Blue renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Blue."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Blue contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokered: Path) -> RenderedSprite:
    """Render one Blue sprite."""
    raise NotImplementedError
