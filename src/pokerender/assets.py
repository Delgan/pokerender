"""Sprite categories and family-specific sprite descriptions."""

from __future__ import annotations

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

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from typing import ClassVar, Literal, TypeIs, cast, get_args, get_type_hints

from .catalog import CatalogEntry, Item, Pokemon, Trainer


class AssetFamily(StrEnum):
    """Kinds of game assets that can have rendered sprites."""

    POKEMON = "pokemon"
    TRAINER = "trainer"
    ITEM = "item"


@cache
def _guard_members(guard: Callable[..., object]) -> frozenset[PokemonCategory]:
    """Return the categories listed in a guard's `TypeIs[Literal[...]]` return type."""
    literal = get_args(get_type_hints(guard)["return"])[0]
    return cast(frozenset[PokemonCategory], frozenset(get_args(literal)))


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

    @staticmethod
    def is_front(
        category: PokemonCategory,
    ) -> TypeIs[Literal[PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY]]:
        """Return whether the given category is a front sprite category."""
        return category in _guard_members(PokemonCategory.is_front)

    @staticmethod
    def is_back(
        category: PokemonCategory,
    ) -> TypeIs[Literal[PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY]]:
        """Return whether the given category is a back sprite category."""
        return category in _guard_members(PokemonCategory.is_back)

    @staticmethod
    def is_shiny(
        category: PokemonCategory,
    ) -> TypeIs[
        Literal[
            PokemonCategory.FRONT_SHINY,
            PokemonCategory.BACK_SHINY,
            PokemonCategory.FOLLOWER_NORTH_SHINY,
            PokemonCategory.FOLLOWER_EAST_SHINY,
            PokemonCategory.FOLLOWER_SOUTH_SHINY,
            PokemonCategory.FOLLOWER_WEST_SHINY,
        ]
    ]:
        """Return whether the given category is a shiny sprite category."""
        return category in _guard_members(PokemonCategory.is_shiny)

    @staticmethod
    def is_regular(
        category: PokemonCategory,
    ) -> TypeIs[
        Literal[
            PokemonCategory.FRONT_REGULAR,
            PokemonCategory.BACK_REGULAR,
            PokemonCategory.FOLLOWER_NORTH_REGULAR,
            PokemonCategory.FOLLOWER_EAST_REGULAR,
            PokemonCategory.FOLLOWER_SOUTH_REGULAR,
            PokemonCategory.FOLLOWER_WEST_REGULAR,
        ]
    ]:
        """Return whether the given category is a regular sprite category."""
        return category in _guard_members(PokemonCategory.is_regular)

    @staticmethod
    def is_follower(
        category: PokemonCategory,
    ) -> TypeIs[
        Literal[
            PokemonCategory.FOLLOWER_NORTH_REGULAR,
            PokemonCategory.FOLLOWER_EAST_REGULAR,
            PokemonCategory.FOLLOWER_SOUTH_REGULAR,
            PokemonCategory.FOLLOWER_WEST_REGULAR,
            PokemonCategory.FOLLOWER_NORTH_SHINY,
            PokemonCategory.FOLLOWER_EAST_SHINY,
            PokemonCategory.FOLLOWER_SOUTH_SHINY,
            PokemonCategory.FOLLOWER_WEST_SHINY,
        ]
    ]:
        """Return whether the given category is a follower sprite category."""
        return category in _guard_members(PokemonCategory.is_follower)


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
