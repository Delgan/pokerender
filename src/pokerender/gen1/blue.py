"""Generation 1 Blue renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal["front-regular", "back-regular"], pokemon: Pokemon
) -> None:
    """Render one Blue sprite."""
    print(f"/gen1/blue/{category}/{pokemon.slug}")
