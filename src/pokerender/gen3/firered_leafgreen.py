"""Generation 3 FireRed/LeafGreen renderer."""

from pathlib import Path

from .._rendering import require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by FireRed/LeafGreen."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether FireRed/LeafGreen contains the requested sprite."""
    return pokemon.generation <= 3 and category in categories() and pokemon.slug != "deoxys-speed"


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokefirered: Path) -> None:
    """Render one FireRed/LeafGreen sprite."""
    print(f"/gen3/firered-leafgreen/{category}/{pokemon.slug}")
