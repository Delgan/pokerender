"""Generation 3 Ruby/Sapphire renderer."""

from typing import Literal

from ..catalog import Pokemon


def render(
    category: Literal[
        "front-regular", "back-regular", "front-shiny", "back-shiny"
    ],
    pokemon: Pokemon,
) -> None:
    """Render one Ruby/Sapphire sprite."""
    print(f"/gen3/ruby-sapphire/{category}/{pokemon.slug}")
