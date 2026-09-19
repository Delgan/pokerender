"""Generation 1 Red renderer."""

from pathlib import Path

from .._rendering import require_supported
from ..catalog import Pokemon


def categories() -> tuple[str, ...]:
    """Return the categories supported by Red."""
    return ("front-regular", "back-regular")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Red contains the requested sprite."""
    return pokemon.generation <= 1 and category in categories()


@require_supported(supports)
def render(category: str, pokemon: Pokemon, pokered: Path) -> None:
    """Render one Red sprite."""
    print(f"/gen1/red/{category}/{pokemon.slug}")
