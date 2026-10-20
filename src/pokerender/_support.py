"""Declarative descriptions of renderer sprite support."""

from dataclasses import dataclass
from typing import Generic, Never, Protocol, TypeGuard, TypeVar, overload

from .assets import (
    AssetFamily,
    ItemCategory,
    ItemSprite,
    PokemonCategory,
    PokemonSprite,
    Sprite,
    SpriteCategory,
    TrainerCategory,
    TrainerSprite,
    categories_for_family,
)

SpriteT_co = TypeVar("SpriteT_co", bound=Sprite, default=Sprite, covariant=True)


@dataclass(frozen=True, slots=True)
class CatalogFilter:
    """Conditions selecting eligible entries from the asset catalog."""

    min_gen: int | None = None
    max_gen: int | None = None
    version: str | None = None
    exclude: tuple[str, ...] = ()
    include_prototypes: bool = False


class _SupportRule[S: Sprite](Protocol):
    @property
    def categories(self) -> tuple[SpriteCategory, ...]: ...

    def supports(self, sprite: Sprite) -> TypeGuard[S]: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class PokemonSupport:
    """One catalog filter applied to a group of Pokémon categories."""

    filter: CatalogFilter
    categories: tuple[PokemonCategory, ...]

    def supports(self, sprite: Sprite) -> TypeGuard[PokemonSprite]:
        """Return whether a Pokémon sprite satisfies its category's constraints."""
        if not isinstance(sprite, PokemonSprite):
            return False
        if sprite.category not in self.categories:
            return False
        catalog_filter = self.filter
        pokemon = sprite.asset
        if not catalog_filter.include_prototypes and pokemon.is_prototype:
            return False
        if catalog_filter.min_gen is not None and pokemon.generation < catalog_filter.min_gen:
            return False
        if catalog_filter.max_gen is not None and pokemon.generation > catalog_filter.max_gen:
            return False
        return pokemon.slug not in catalog_filter.exclude


@dataclass(frozen=True, slots=True, kw_only=True)
class ItemSupport:
    """One catalog filter applied to a group of item categories."""

    filter: CatalogFilter
    categories: tuple[ItemCategory, ...]

    def supports(self, sprite: Sprite) -> TypeGuard[ItemSprite]:
        """Return whether an item sprite satisfies its category's constraints."""
        if not isinstance(sprite, ItemSprite):
            return False
        if sprite.category not in self.categories:
            return False
        catalog_filter = self.filter
        if sprite.asset.slug in catalog_filter.exclude:
            return False
        generations = sprite.asset.generations
        return bool(generations) and any(
            (catalog_filter.min_gen is None or generation >= catalog_filter.min_gen)
            and (catalog_filter.max_gen is None or generation <= catalog_filter.max_gen)
            for generation in generations
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainerSupport:
    """One catalog filter applied to a group of trainer categories."""

    filter: CatalogFilter
    categories: tuple[TrainerCategory, ...]

    def supports(self, sprite: Sprite) -> TypeGuard[TrainerSprite]:
        """Return whether a trainer sprite satisfies its category's constraints."""
        if not isinstance(sprite, TrainerSprite):
            return False
        if sprite.category not in self.categories:
            return False
        catalog_filter = self.filter
        trainer = sprite.asset
        if trainer.is_prototype and not catalog_filter.include_prototypes:
            return False
        if catalog_filter.version is not None and catalog_filter.version not in trainer.versions:
            return False
        if catalog_filter.min_gen is not None and trainer.generation < catalog_filter.min_gen:
            return False
        if catalog_filter.max_gen is not None and trainer.generation > catalog_filter.max_gen:
            return False
        return trainer.slug not in catalog_filter.exclude


@dataclass(frozen=True, slots=True)
class SupportSpec(Generic[SpriteT_co]):
    """Public query interface for a renderer's sprite support.

    Rules sharing a category are alternatives: any matching filter grants support.
    """

    rules: tuple[_SupportRule[SpriteT_co], ...]

    @overload
    def __init__(self: "SupportSpec[Never]") -> None: ...

    @overload
    def __init__(self, *rules: _SupportRule[SpriteT_co]) -> None: ...

    def __init__(self, *rules: _SupportRule[SpriteT_co]) -> None:
        """Create a specification from zero or more typed support rules."""
        object.__setattr__(self, "rules", rules)

    def families(self) -> tuple[AssetFamily, ...]:
        """Return the families with at least one supported category."""
        return tuple(family for family in AssetFamily if self.categories(family))

    def categories(self, family: AssetFamily) -> tuple[SpriteCategory, ...]:
        """Return the categories supported for a family."""
        return tuple(
            category
            for category in categories_for_family(family)
            if any(
                category is supported_category
                for rule in self.rules
                for supported_category in rule.categories
            )
        )

    def supports(self, sprite: Sprite) -> TypeGuard[SpriteT_co]:
        """Return whether any rule supports a sprite, narrowing its type."""
        return any(rule.supports(sprite) for rule in self.rules)
