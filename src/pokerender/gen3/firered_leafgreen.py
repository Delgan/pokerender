"""Generation 3 FireRed/LeafGreen renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal[
        "front-regular", "back-regular", "front-shiny", "back-shiny"
    ],
    pokemon: Pokemon,
) -> None:
    """Render one FireRed/LeafGreen sprite."""
    print(f"/gen3/firered-leafgreen/{category}/{pokemon.slug}")
