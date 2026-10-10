"""Declarative descriptions of renderer sprite support."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import singledispatchmethod
from typing import Generic, TypeGuard, TypeVar

from .assets import AssetFamily, Sprite, SpriteCategory, categories_for_family
from .catalog import Pokemon, Trainer

type SupportFor = Callable[[SpriteCategory], "Support | None"]
type SupportSpecGetter[S: Sprite = Sprite] = Callable[[], "SupportSpec[S]"]

SpriteT_co = TypeVar("SpriteT_co", bound=Sprite, default=Sprite, covariant=True)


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
class SupportSpec(Generic[SpriteT_co]):
    """Public query interface for a renderer's sprite support."""

    _sprite_type: tuple[type[SpriteT_co], ...]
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

    def supports(self, sprite: Sprite) -> TypeGuard[SpriteT_co]:
        """Return whether a sprite has the accepted type and support constraints."""
        if not isinstance(sprite, self._sprite_type):
            return False
        support = self._support_for(sprite.category)
        return support is not None and support.matches(sprite.asset)


def support_spec_from_matcher[S: Sprite](
    sprite_type: tuple[type[S], ...],
) -> Callable[[SupportFor], SupportSpecGetter[S]]:
    """Turn a category support matcher into a cached, typed support-spec getter."""

    def decorator(support_for: SupportFor) -> SupportSpecGetter[S]:
        spec = SupportSpec[S](sprite_type, support_for)

        def get_support_spec() -> SupportSpec[S]:
            return spec

        return get_support_spec

    return decorator
