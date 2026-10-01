"""Asset families and family-specific sprite requests."""

from dataclasses import dataclass
from enum import StrEnum

from .catalog import Pokemon


class AssetFamily(StrEnum):
    """Kinds of game assets that can have rendered sprites."""

    POKEMON = "pokemon"


class PokemonCategory(StrEnum):
    """Rendering categories for Pokémon sprites."""

    FRONT_REGULAR = "front-regular"
    BACK_REGULAR = "back-regular"
    FRONT_SHINY = "front-shiny"
    BACK_SHINY = "back-shiny"


@dataclass(frozen=True, slots=True)
class PokemonRequest:
    """A request to render one Pokémon in a particular category."""

    asset: Pokemon
    category: PokemonCategory

    @property
    def family(self) -> AssetFamily:
        """Return the family used in the request's canonical path."""
        return AssetFamily.POKEMON


type SpriteRequest = PokemonRequest
