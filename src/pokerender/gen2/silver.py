"""Generation 2 Silver renderer."""

from ..catalog import Pokemon
from .._rendering import require_supported


def categories() -> tuple[str, ...]:
    """Return the categories supported by Silver."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Silver contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon) -> None:
    """Render one Silver sprite."""
    print(f"/gen2/silver/{category}/{pokemon.slug}")
