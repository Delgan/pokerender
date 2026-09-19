"""Generation 1 Yellow renderer."""

from ..catalog import Pokemon
from .._rendering import require_supported


def categories() -> tuple[str, ...]:
    """Return the categories supported by Yellow."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Yellow contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon) -> None:
    """Render one Yellow sprite."""
    print(f"/gen1/yellow/{category}/{pokemon.slug}")
