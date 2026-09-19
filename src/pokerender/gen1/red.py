"""Generation 1 Red renderer."""

from ..catalog import Pokemon
from .._rendering import require_supported


def categories() -> tuple[str, ...]:
    """Return the categories supported by Red."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Red contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon) -> None:
    """Render one Red sprite."""
    print(f"/gen1/red/{category}/{pokemon.slug}")
