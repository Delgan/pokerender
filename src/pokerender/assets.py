"""Sprite categories and family-specific sprite descriptions."""

__all__ = [
    "AssetFamily",
    "PokemonCategory",
    "PokemonSprite",
    "Sprite",
    "SpriteCategory",
    "TrainerCategory",
    "TrainerSprite",
    # Below helpers should *not* be exposed in theory. Maybe reconsider some class designs.
    "categories_for_family",
    "family_for_category",
]

from dataclasses import dataclass
from enum import StrEnum
from typing import assert_never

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
    ICON = "icon"


class TrainerCategory(StrEnum):
    """Rendering categories for trainer sprites."""

    FRONT = "front"


type SpriteCategory = PokemonCategory | TrainerCategory


@dataclass(frozen=True, slots=True)
class _Sprite[T, C: SpriteCategory]:
    asset: T
    category: C

    @property
    def family(self) -> AssetFamily:
        """Return the family associated with this sprite's category."""
        return family_for_category(self.category)


@dataclass(frozen=True, slots=True)
class PokemonSprite[C: PokemonCategory = PokemonCategory](_Sprite[Pokemon, C]):
    """A Pokémon paired with one of its sprite categories."""


@dataclass(frozen=True, slots=True)
class TrainerSprite[C: TrainerCategory = TrainerCategory](_Sprite[Trainer, C]):
    """A trainer paired with one of its sprite categories."""


type Sprite = PokemonSprite | TrainerSprite


def family_for_category(category: SpriteCategory) -> AssetFamily:
    """Return the family associated with a sprite category."""
    match category:
        case PokemonCategory():
            return AssetFamily.POKEMON
        case TrainerCategory():
            return AssetFamily.TRAINER
        case _:
            assert_never(category)


def categories_for_family(family: AssetFamily) -> tuple[SpriteCategory, ...]:
    """Return all sprite categories belonging to a family."""
    match family:
        case AssetFamily.POKEMON:
            return tuple(PokemonCategory)
        case AssetFamily.TRAINER:
            return tuple(TrainerCategory)
        case _:
            assert_never(family)
