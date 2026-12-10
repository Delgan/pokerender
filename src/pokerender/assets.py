"""Sprite categories and family-specific sprite descriptions."""

__all__ = [
    "AssetFamily",
    "ItemCategory",
    "ItemSprite",
    "PokemonCategory",
    "PokemonSprite",
    "Sprite",
    "SpriteCategory",
    "TrainerCategory",
    "TrainerSprite",
]

from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, Literal

from .catalog import CatalogEntry, Item, Pokemon, Trainer


class AssetFamily(StrEnum):
    """Kinds of game assets that can have rendered sprites."""

    POKEMON = "pokemon"
    TRAINER = "trainer"
    ITEM = "item"


class PokemonCategory(StrEnum):
    """Rendering categories for Pokémon sprites."""

    FRONT_REGULAR = "front-regular"
    BACK_REGULAR = "back-regular"
    FRONT_SHINY = "front-shiny"
    BACK_SHINY = "back-shiny"
    ICON = "icon"
    FOLLOWER_NORTH_REGULAR = "follower-north-regular"
    FOLLOWER_EAST_REGULAR = "follower-east-regular"
    FOLLOWER_SOUTH_REGULAR = "follower-south-regular"
    FOLLOWER_WEST_REGULAR = "follower-west-regular"
    FOLLOWER_NORTH_SHINY = "follower-north-shiny"
    FOLLOWER_EAST_SHINY = "follower-east-shiny"
    FOLLOWER_SOUTH_SHINY = "follower-south-shiny"
    FOLLOWER_WEST_SHINY = "follower-west-shiny"

    def is_front(self) -> bool:
        """Return whether this is a front sprite category."""
        return self in (PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY)

    def is_back(self) -> bool:
        """Return whether this is a back sprite category."""
        return self in (PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY)

    def is_shiny(self) -> bool:
        """Return whether this is a shiny sprite category."""
        return self in (
            PokemonCategory.FRONT_SHINY,
            PokemonCategory.BACK_SHINY,
            PokemonCategory.FOLLOWER_NORTH_SHINY,
            PokemonCategory.FOLLOWER_EAST_SHINY,
            PokemonCategory.FOLLOWER_SOUTH_SHINY,
            PokemonCategory.FOLLOWER_WEST_SHINY,
        )

    def is_regular(self) -> bool:
        """Return whether this is a regular sprite category."""
        return self in (
            PokemonCategory.FRONT_REGULAR,
            PokemonCategory.BACK_REGULAR,
            PokemonCategory.FOLLOWER_NORTH_REGULAR,
            PokemonCategory.FOLLOWER_EAST_REGULAR,
            PokemonCategory.FOLLOWER_SOUTH_REGULAR,
            PokemonCategory.FOLLOWER_WEST_REGULAR,
        )

    def is_follower(self) -> bool:
        """Return whether this is a follower sprite category."""
        return self in (
            PokemonCategory.FOLLOWER_NORTH_REGULAR,
            PokemonCategory.FOLLOWER_EAST_REGULAR,
            PokemonCategory.FOLLOWER_SOUTH_REGULAR,
            PokemonCategory.FOLLOWER_WEST_REGULAR,
            PokemonCategory.FOLLOWER_NORTH_SHINY,
            PokemonCategory.FOLLOWER_EAST_SHINY,
            PokemonCategory.FOLLOWER_SOUTH_SHINY,
            PokemonCategory.FOLLOWER_WEST_SHINY,
        )


class TrainerCategory(StrEnum):
    """Rendering categories for trainer sprites."""

    FRONT = "front"


class ItemCategory(StrEnum):
    """Rendering categories for item sprites."""

    ICON = "icon"


type SpriteCategory = PokemonCategory | TrainerCategory | ItemCategory


@dataclass(frozen=True, slots=True)
class _Sprite[T: CatalogEntry, U: SpriteCategory]:
    asset: T
    category: U


@dataclass(frozen=True, slots=True)
class PokemonSprite(_Sprite[Pokemon, PokemonCategory]):
    """A Pokémon paired with one of its sprite categories."""

    family: ClassVar[Literal[AssetFamily.POKEMON]] = AssetFamily.POKEMON


@dataclass(frozen=True, slots=True)
class TrainerSprite(_Sprite[Trainer, TrainerCategory]):
    """A trainer paired with one of its sprite categories."""

    family: ClassVar[Literal[AssetFamily.TRAINER]] = AssetFamily.TRAINER


@dataclass(frozen=True, slots=True)
class ItemSprite(_Sprite[Item, ItemCategory]):
    """An item paired with one of its sprite categories."""

    family: ClassVar[Literal[AssetFamily.ITEM]] = AssetFamily.ITEM


type Sprite = PokemonSprite | TrainerSprite | ItemSprite
