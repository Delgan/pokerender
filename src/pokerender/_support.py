"""Declarative descriptions of renderer sprite support."""

from dataclasses import dataclass
from typing import Generic, Never, Protocol, TypeGuard, TypeVar, assert_never, overload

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
)
from .catalog import CatalogEntry, Item, Pokemon, Trainer

SpriteT_co = TypeVar("SpriteT_co", bound=Sprite, default=Sprite, covariant=True)


@dataclass(frozen=True, slots=True)
class _AssetSet[T: CatalogEntry]:
    gen: int
    exclude: tuple[str, ...] = ()
    include: tuple[str, ...] = ()

    def contains(self, asset: T) -> bool:
        if asset.slug in self.include:
            return True
        return self.gen in asset.generations and asset.slug not in self.exclude


class PokemonSet(_AssetSet[Pokemon]):
    pass


class TrainerSet(_AssetSet[Trainer]):
    pass


class ItemSet(_AssetSet[Item]):
    pass


type SpriteSet = PokemonSet | TrainerSet | ItemSet


class SupportProtocol[S: Sprite](Protocol):
    @property
    def category(self) -> SpriteCategory: ...

    def supports(self, sprite: Sprite) -> TypeGuard[S]: ...


type _PokemonSupport = Support[PokemonSprite, PokemonCategory, PokemonSet]
type _TrainerSupport = Support[TrainerSprite, TrainerCategory, TrainerSet]
type _ItemSupport = Support[ItemSprite, ItemCategory, ItemSet]


@dataclass(frozen=True, slots=True)
class Support[S: Sprite, T: SpriteCategory, U: SpriteSet]:
    category: T
    set: U

    @overload
    def __init__(self: _PokemonSupport, category: PokemonCategory, set: PokemonSet) -> None: ...

    @overload
    def __init__(self: _TrainerSupport, category: TrainerCategory, set: TrainerSet) -> None: ...

    @overload
    def __init__(self: _ItemSupport, category: ItemCategory, set: ItemSet) -> None: ...

    def __init__(self, category: T, set: U) -> None:
        object.__setattr__(self, "category", category)
        object.__setattr__(self, "set", set)

    def supports(self, sprite: Sprite) -> TypeGuard[S]:
        if sprite.category is not self.category:
            return False

        match sprite, self.set:
            case PokemonSprite(), PokemonSet():
                return self.set.contains(sprite.asset)
            case TrainerSprite(), TrainerSet():
                return self.set.contains(sprite.asset)
            case ItemSprite(), ItemSet():
                return self.set.contains(sprite.asset)
            case _:
                return False


@dataclass(frozen=True, slots=True)
class SupportSpec(Generic[SpriteT_co]):
    """Public query interface for a renderer's sprite support."""

    rules: tuple[SupportProtocol[SpriteT_co], ...]

    @overload
    def __init__(self: "SupportSpec[Never]") -> None: ...

    @overload
    def __init__(self, *rules: SupportProtocol[SpriteT_co]) -> None: ...

    def __init__(self, *rules: SupportProtocol[SpriteT_co]) -> None:
        """Create a specification from zero or more typed support rules."""
        object.__setattr__(self, "rules", rules)

    def families(self) -> tuple[AssetFamily, ...]:
        """Return the families with at least one supported category."""
        return tuple(family for family in AssetFamily if self.categories(family))

    def categories(self, family: AssetFamily) -> tuple[SpriteCategory, ...]:
        """Return the categories supported for a family."""
        match family:
            case AssetFamily.POKEMON:
                all_categories = tuple(PokemonCategory)
            case AssetFamily.TRAINER:
                all_categories = tuple(TrainerCategory)
            case AssetFamily.ITEM:
                all_categories = tuple(ItemCategory)
            case _:
                assert_never(family)

        return tuple(
            category
            for category in all_categories
            if any(category is rule.category for rule in self.rules)
        )

    def supports(self, sprite: Sprite) -> TypeGuard[SpriteT_co]:
        """Return whether any rule supports a sprite, narrowing its type."""
        return any(rule.supports(sprite) for rule in self.rules)
