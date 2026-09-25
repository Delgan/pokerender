"""Generation 1 Blue renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, Rgb555ConversionMethod, require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Blue."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Blue contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(
    category: str,
    pokemon: Pokemon,
    pokered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Blue sprite."""
    raise NotImplementedError
