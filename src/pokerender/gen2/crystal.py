"""Generation 2 Crystal renderer."""

from ..catalog import Pokemon
from .._rendering import require_supported


def categories() -> tuple[str, ...]:
    """Return the categories supported by Crystal."""
    return (
        "front-regular", "back-regular", "front-shiny", "back-shiny",
        "front-regular-animated", "front-shiny-animated",
    )


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Crystal contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon) -> None:
    """Render one Crystal sprite."""
    print(f"/gen2/crystal/{category}/{pokemon.slug}")
