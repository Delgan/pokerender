"""Asset families and family-specific sprite requests."""

from dataclasses import dataclass
from enum import StrEnum

from .catalog import Pokemon, Trainer


class AssetFamily(StrEnum):
    """Kinds of game assets that can have rendered sprites."""

    POKEMON = "pokemon"
    TRAINER = "trainer"


class PokemonCategory(StrEnum):
    """Rendering categories for Pokémon sprites."""

    FRONT_REGULAR = "front-regular"
    BACK_REGULAR = "back-regular"
    FRONT_SHINY = "front-shiny"
    BACK_SHINY = "back-shiny"


class TrainerCategory(StrEnum):
    """Rendering categories for trainer sprites."""

    FRONT = "front"


type AssetCategory = PokemonCategory | TrainerCategory


@dataclass(frozen=True, slots=True)
class PokemonRequest:
    """A request to render one Pokémon in a particular category."""

    asset: Pokemon
    category: PokemonCategory

    @property
    def family(self) -> AssetFamily:
        """Return the family used in the request's canonical path."""
        return AssetFamily.POKEMON


@dataclass(frozen=True, slots=True)
class TrainerRequest:
    """A request to render a trainer in a particular category."""

    asset: Trainer
    category: TrainerCategory

    @property
    def family(self) -> AssetFamily:
        """Return the family used by the request's canonical path."""
        return AssetFamily.TRAINER


type SpriteRequest = PokemonRequest | TrainerRequest
