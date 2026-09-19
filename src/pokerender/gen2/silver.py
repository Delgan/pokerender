"""Generation 2 Silver renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal["front-regular", "back-regular", "front-shiny", "back-shiny"],
    pokemon: Pokemon,
) -> None:
    """Render one Silver sprite."""
    print(f"/gen2/silver/{category}/{pokemon.slug}")
