"""Generation 3 Emerald renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal[
        "front-regular", "back-regular", "front-shiny", "back-shiny",
        "front-regular-animated", "front-shiny-animated",
        "back-shiny-animated", "back-regular-animated",
    ],
    pokemon: Pokemon,
) -> None:
    """Render one Emerald sprite."""
    print(f"/gen3/emerald/{category}/{pokemon.slug}")
