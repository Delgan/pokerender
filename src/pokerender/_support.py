"""Declarative descriptions of renderer sprite support."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import singledispatchmethod

from .assets import AssetFamily, Sprite, SpriteCategory, categories_for_family
from .catalog import Pokemon, Trainer

type SupportFor = Callable[[SpriteCategory], "Support | None"]
type SupportSpecGetter = Callable[[], "SupportSpec"]


@dataclass(frozen=True, slots=True)
class Support:
    """Constraints an asset must satisfy to be supported in one category."""

    min_gen: int | None = None
    max_gen: int | None = None
    version: str | None = None
    exclude: tuple[str, ...] = ()
    include_prototypes: bool = False

    @singledispatchmethod
    def matches(self, asset: Pokemon | Trainer) -> bool:
        """Return whether an asset satisfies these constraints."""
        raise TypeError(f"unsupported asset type: {type(asset).__name__}")

    @matches.register(Pokemon)
    def _matches_pokemon(self, asset: Pokemon) -> bool:
        if not self.include_prototypes and asset.is_prototype:
            return False
        if self.min_gen is not None and asset.generation < self.min_gen:
            return False
        if self.max_gen is not None and asset.generation > self.max_gen:
            return False
        return asset.slug not in self.exclude

    @matches.register(Trainer)
    def _matches_trainer(self, asset: Trainer) -> bool:
        if self.version and self.version not in asset.versions:
            return False
        if self.min_gen is not None and asset.generation < self.min_gen:
            return False
        if self.max_gen is not None and asset.generation > self.max_gen:
            return False
        return asset.slug not in self.exclude


@dataclass(frozen=True, slots=True)
class SupportSpec:
    """Public query interface for a renderer's sprite support."""

    _support_for: SupportFor

    def families(self) -> tuple[AssetFamily, ...]:
        """Return the families with at least one supported category."""
        return tuple(
            family
            for family in AssetFamily
            if any(
                self._support_for(category) is not None
                for category in categories_for_family(family)
            )
        )

    def categories(self, family: AssetFamily) -> tuple[SpriteCategory, ...]:
        """Return the categories supported for a family."""
        return tuple(
            category
            for category in categories_for_family(family)
            if self._support_for(category) is not None
        )

    def supports(self, sprite: Sprite) -> bool:
        """Return whether a sprite is supported."""
        support = self._support_for(sprite.category)
        return support is not None and support.matches(sprite.asset)


def support_spec_from_matcher(support_for: SupportFor) -> SupportSpecGetter:
    """Turn a category support matcher into a cached support-spec getter."""
    spec = SupportSpec(support_for)

    def get_support_spec() -> SupportSpec:
        return spec

    return get_support_spec
