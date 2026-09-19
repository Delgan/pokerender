"""Generation 2 Gold renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal[
        "front-regular", "back-regular", "front-shiny", "back-shiny"
    ],
    pokemon: Pokemon,
) -> None:
    """Render one Gold sprite."""
    print(f"/gen2/gold/{category}/{pokemon.slug}")
