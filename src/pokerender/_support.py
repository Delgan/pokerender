"""Declarative, per-category description of what a renderer supports."""

from collections.abc import Callable
from dataclasses import dataclass

from .assets import AssetCategory, AssetFamily, PokemonCategory, SpriteRequest, TrainerCategory
from .catalog import Pokemon, Trainer

type SupportFor = Callable[[AssetFamily, AssetCategory], "Support | None"]


@dataclass(frozen=True, slots=True)
class Support:
    """Constraints an asset must satisfy to be supported in one family/category."""

    min_gen: int | None = None
    max_gen: int | None = None
    version: str | None = None
    exclude: tuple[str, ...] = ()

    def matches(self, asset: Pokemon | Trainer) -> bool:
        """Return whether an asset satisfies these constraints."""
        if self.min_gen is not None and asset.generation < self.min_gen:
            return False
        if self.max_gen is not None and asset.generation > self.max_gen:
            return False
        if self.version and self.version not in getattr(asset, "versions", []):
            return False
        return asset.slug not in self.exclude


def category_enum_for(family: AssetFamily) -> type[AssetCategory]:
    """Return the category enum associated with a family."""
    match family:
        case AssetFamily.POKEMON:
            return PokemonCategory
        case AssetFamily.TRAINER:
            return TrainerCategory


def families(support_for: SupportFor) -> tuple[AssetFamily, ...]:
    """Return the families with at least one supported category."""
    return tuple(
        family
        for family in AssetFamily
        if any(support_for(family, category) is not None for category in category_enum_for(family))
    )


def categories(support_for: SupportFor, family: AssetFamily) -> tuple[AssetCategory, ...]:
    """Return the categories supported for a family."""
    return tuple(
        category
        for category in category_enum_for(family)
        if support_for(family, category) is not None
    )


def supports(support_for: SupportFor, request: SpriteRequest) -> bool:
    """Return whether a request is supported."""
    support = support_for(request.family, request.category)
    return support is not None and support.matches(request.asset)
