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
    OVERWORLD_TOP = "overworld-top"
    OVERWORLD_LEFT = "overworld-left"
    OVERWORLD_RIGHT = "overworld-right"
    OVERWORLD_BOTTOM = "overworld-bottom"

    def is_front(self) -> bool:
        """Return whether this is a front sprite category."""
        return self in (PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY)

    def is_back(self) -> bool:
        """Return whether this is a back sprite category."""
        return self in (PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY)

    def is_shiny(self) -> bool:
        """Return whether this is a shiny sprite category."""
        return self in (PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY)

    def is_regular(self) -> bool:
        """Return whether this is a regular sprite category."""
        return self in (PokemonCategory.FRONT_REGULAR, PokemonCategory.BACK_REGULAR)

    def is_overworld(self) -> bool:
        """Return whether this is an overworld sprite category."""
        return self in (
            PokemonCategory.OVERWORLD_TOP,
            PokemonCategory.OVERWORLD_LEFT,
            PokemonCategory.OVERWORLD_RIGHT,
            PokemonCategory.OVERWORLD_BOTTOM,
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
