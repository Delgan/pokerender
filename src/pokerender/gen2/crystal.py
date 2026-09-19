"""Generation 2 Crystal renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal[
        "front-regular",
        "back-regular",
        "front-shiny",
        "back-shiny",
        "front-regular-animated",
        "front-shiny-animated",
    ],
    pokemon: Pokemon,
) -> None:
    """Render one Crystal sprite."""
    print(f"/gen2/crystal/{category}/{pokemon.slug}")
