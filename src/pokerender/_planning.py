"""Turn user selections into concrete, renderable sprite tasks."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import assert_never

from ._registry import (
    RendererGeneration,
    RendererSeries,
    RendererVersion,
    get_renderer_info,
)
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
    family_for_category,
)
from .catalog import Catalog, Item, Pokemon, Trainer, by_slug


@dataclass(frozen=True, slots=True)
class RenderTask:
    """One concrete sprite to render."""

    version: RendererVersion
    sprite: Sprite

    @property
    def generation(self) -> RendererGeneration:
        """Return the renderer generation containing this task."""
        return get_renderer_info(self.version).generation

    @property
    def series(self) -> RendererSeries:
        """Return the renderer series containing this task."""
        return get_renderer_info(self.version).series

    @property
    def family(self) -> AssetFamily:
        """Return the asset family of this sprite."""
        return self.sprite.family

    @property
    def category(self) -> SpriteCategory:
        """Return the rendering category of this sprite."""
        return self.sprite.category

    @property
    def slug(self) -> str:
        """Return the slug of the sprite's asset."""
        return self.sprite.asset.slug

    @property
    def identity(self) -> tuple[RendererVersion, AssetFamily, SpriteCategory, str]:
        """Return the unique identity of this task."""
        return self.version, self.family, self.category, self.slug

    @property
    def path(self) -> str:
        """Return the task's canonical path used by selection filters."""
        return (
            f"{self.generation}/{self.series}/{self.version}/{self.family}/"
            f"{self.category}/{self.slug}"
        )


def filter_sprite_tasks(
    tasks: Iterable[RenderTask], patterns: tuple[str, ...]
) -> Iterator[RenderTask]:
    """Yield tasks matching an include pattern and no exclude pattern."""
    if not patterns:
        yield from tasks
        return

    include_patterns = tuple(pattern for pattern in patterns if not pattern.startswith("!"))
    exclude_patterns = tuple(pattern[1:] for pattern in patterns if pattern.startswith("!"))

    for task in tasks:
        path = PurePosixPath(task.path)
        if any(path.full_match(pattern) for pattern in exclude_patterns):
            continue
        if not include_patterns:
            yield task
        if any(path.full_match(pattern) for pattern in include_patterns):
            yield task


def supported_generations() -> tuple[RendererGeneration, ...]:
    """Return the supported generations."""
    return tuple(sorted({get_renderer_info(version).generation for version in RendererVersion}))


def supported_series(generation: RendererGeneration) -> tuple[RendererSeries, ...]:
    """Return the supported series for a generation."""
    if generation not in supported_generations():
        raise ValueError(f"unsupported generation: {generation}")
    return tuple(
        series
        for series in RendererSeries
        if any(
            get_renderer_info(version).generation is generation
            and get_renderer_info(version).series is series
            for version in RendererVersion
        )
    )


def supported_versions(
    generation: RendererGeneration, series: RendererSeries
) -> tuple[RendererVersion, ...]:
    """Return the supported versions for a generation and series."""
    if series not in supported_series(generation):
        raise ValueError(f"unsupported series for {generation}: {series}")
    return tuple(
        version
        for version in RendererVersion
        if get_renderer_info(version).generation is generation
        and get_renderer_info(version).series is series
    )


def supported_families(version: RendererVersion) -> tuple[AssetFamily, ...]:
    """Return the asset families supported by a renderer version."""
    return get_renderer_info(version).support_spec.families()


def supported_categories(
    version: RendererVersion, family: AssetFamily
) -> tuple[SpriteCategory, ...]:
    """Return the categories supported for a family and renderer version."""
    support_spec = get_renderer_info(version).support_spec
    if family not in support_spec.families():
        raise ValueError(f"unsupported family for {version}: {family}")
    return support_spec.categories(family)


def _available_pokemon_in_generation(
    catalog: Iterable[Pokemon], generation: int
) -> Iterator[Pokemon]:
    """Yield Pokémon available in a generation."""
    for pokemon in catalog:
        if not pokemon.generations or any(
            asset_generation <= generation for asset_generation in pokemon.generations
        ):
            yield pokemon


def _available_trainers_in_generation(
    catalog: Iterable[Trainer], generation: int
) -> Iterator[Trainer]:
    """Yield trainers available in a generation."""
    for trainer in catalog:
        if not trainer.generations or any(
            asset_generation <= generation for asset_generation in trainer.generations
        ):
            yield trainer


def _available_items_in_generation(catalog: Iterable[Item], generation: int) -> Iterator[Item]:
    """Yield items available in a generation."""
    for item in catalog:
        if any(asset_generation <= generation for asset_generation in item.generations):
            yield item


def plan_category_sprites(
    *,
    catalog: Catalog,
    version: RendererVersion,
    category: SpriteCategory,
    slug: str | None,
) -> Iterator[RenderTask]:
    """Yield tasks for one category."""
    renderer_info = get_renderer_info(version)
    support_spec = renderer_info.support_spec
    family = family_for_category(category)
    if category not in support_spec.categories(family):
        raise ValueError(f"unsupported category for {version}/{family}: {category}")

    generation_number = renderer_info.generation.value

    match category, slug:
        case PokemonCategory(), str():
            pokemon = by_slug(catalog.pokemon, slug)
            yield RenderTask(version, PokemonSprite(pokemon, category))
        case PokemonCategory(), None:
            for pokemon in _available_pokemon_in_generation(catalog.pokemon, generation_number):
                sprite = PokemonSprite(pokemon, category)
                if support_spec.supports(sprite):
                    yield RenderTask(version, sprite)
        case TrainerCategory(), str():
            trainer = by_slug(catalog.trainers, slug)
            yield RenderTask(version, TrainerSprite(trainer, category))
        case TrainerCategory(), None:
            for trainer in _available_trainers_in_generation(catalog.trainers, generation_number):
                sprite = TrainerSprite(trainer, category)
                if support_spec.supports(sprite):
                    yield RenderTask(version, sprite)
        case ItemCategory(), str():
            item = by_slug(catalog.items, slug)
            yield RenderTask(version, ItemSprite(item, category))
        case ItemCategory(), None:
            for item in _available_items_in_generation(catalog.items, generation_number):
                sprite = ItemSprite(item, category)
                if support_spec.supports(sprite):
                    yield RenderTask(version, sprite)
        case _:
            assert_never(category)


def plan_family_sprites(
    *, catalog: Catalog, version: RendererVersion, family: AssetFamily
) -> Iterator[RenderTask]:
    """Yield tasks for every category in one family and version."""
    for category in supported_categories(version, family):
        yield from plan_category_sprites(
            catalog=catalog,
            version=version,
            category=category,
            slug=None,
        )


def plan_version_sprites(*, catalog: Catalog, version: RendererVersion) -> Iterator[RenderTask]:
    """Yield tasks for every family in one version."""
    for family in supported_families(version):
        yield from plan_family_sprites(catalog=catalog, version=version, family=family)


def plan_series_sprites(
    *, catalog: Catalog, generation: RendererGeneration, series: RendererSeries
) -> Iterator[RenderTask]:
    """Yield tasks for every version in one series."""
    for version in supported_versions(generation, series):
        yield from plan_version_sprites(catalog=catalog, version=version)


def plan_gen_sprites(*, catalog: Catalog, generation: RendererGeneration) -> Iterator[RenderTask]:
    """Yield tasks for every series in one generation."""
    for series in supported_series(generation):
        yield from plan_series_sprites(catalog=catalog, generation=generation, series=series)


def plan_all_sprites(*, catalog: Catalog) -> Iterator[RenderTask]:
    """Yield tasks for every supported generation, series, version, and family."""
    for generation in supported_generations():
        yield from plan_gen_sprites(catalog=catalog, generation=generation)
