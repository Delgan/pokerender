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

import dataclasses as _dataclasses
import enum as _enum
import typing as _typing

from . import catalog as _catalog


class AssetFamily(_enum.StrEnum):
    """Kinds of game assets that can have rendered sprites."""

    POKEMON = "pokemon"
    TRAINER = "trainer"


class PokemonCategory(_enum.StrEnum):
    """Rendering categories for Pokémon sprites."""

    FRONT_REGULAR = "front-regular"
    BACK_REGULAR = "back-regular"
    FRONT_SHINY = "front-shiny"
    BACK_SHINY = "back-shiny"


class TrainerCategory(_enum.StrEnum):
    """Rendering categories for trainer sprites."""

    FRONT = "front"


type SpriteCategory = PokemonCategory | TrainerCategory


@_dataclasses.dataclass(frozen=True, slots=True)
class _Sprite[T, C: SpriteCategory]:
    asset: T
    category: C

    @property
    def family(self) -> AssetFamily:
        """Return the family associated with this sprite's category."""
        return family_for_category(self.category)


@_dataclasses.dataclass(frozen=True, slots=True)
class PokemonSprite[C: PokemonCategory = PokemonCategory](_Sprite[_catalog.Pokemon, C]):
    """A Pokémon paired with one of its sprite categories."""


@_dataclasses.dataclass(frozen=True, slots=True)
class TrainerSprite[C: TrainerCategory = TrainerCategory](_Sprite[_catalog.Trainer, C]):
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
            _typing.assert_never(category)


def categories_for_family(family: AssetFamily) -> tuple[SpriteCategory, ...]:
    """Return all sprite categories belonging to a family."""
    match family:
        case AssetFamily.POKEMON:
            return tuple(PokemonCategory)
        case AssetFamily.TRAINER:
            return tuple(TrainerCategory)
        case _:
            _typing.assert_never(family)
