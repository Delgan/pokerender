"""Generation 1 Red renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal["front-regular", "back-regular"], pokemon: Pokemon
) -> None:
    """Render one Red sprite."""
    print(f"/gen1/red/{category}/{pokemon.slug}")
