"""Generation 1 Blue renderer."""

from ..catalog import Pokemon
from .._rendering import require_supported


def categories() -> tuple[str, ...]:
    """Return the categories supported by Blue."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Blue contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon) -> None:
    """Render one Blue sprite."""
    print(f"/gen1/blue/{category}/{pokemon.slug}")
