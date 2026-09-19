"""Generation 1 Yellow renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal["front-regular", "back-regular"], pokemon: Pokemon
) -> None:
    """Render one Yellow sprite."""
    print(f"/gen1/yellow/{category}/{pokemon.slug}")
