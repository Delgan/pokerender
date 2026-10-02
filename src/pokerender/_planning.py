"""Turn user selections into concrete, renderable sprite tasks."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import assert_never

from . import _support
from ._registry import RendererVersion, get_generation, get_renderer
from .assets import (
    AssetCategory,
    AssetFamily,
    PokemonCategory,
    PokemonRequest,
    SpriteRequest,
    TrainerCategory,
    TrainerRequest,
)
from .catalog import Catalog, by_slug, up_to


@dataclass(frozen=True, slots=True)
class SpriteTask:
    """One concrete sprite to render."""

    version: RendererVersion
    request: SpriteRequest

    @property
    def generation(self) -> int:
        """Return the generation containing this task's renderer."""
        return get_generation(self.version)

    @property
    def family(self) -> AssetFamily:
        """Return the asset family of this request."""
        return self.request.family

    @property
    def category(self) -> AssetCategory:
        """Return the rendering category of this request."""
        return self.request.category

    @property
    def slug(self) -> str:
        """Return the slug of the requested asset."""
        return self.request.asset.slug

    @property
    def identity(self) -> tuple[RendererVersion, AssetFamily, AssetCategory, str]:
        """Return the unique identity of this task."""
        return self.version, self.family, self.category, self.slug

    @property
    def path(self) -> str:
        """Return the task's canonical path used by selection filters."""
        return f"gen{self.generation}/{self.version}/{self.family}/{self.category}/{self.slug}"


def filter_sprite_tasks(tasks: Iterable[SpriteTask], patterns: tuple[str, ...]):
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


def supported_generations():
    """Return the supported generations."""
    return tuple(sorted({get_generation(version) for version in RendererVersion}))


def supported_versions(generation: int) -> tuple[RendererVersion, ...]:
    """Return the supported versions for a generation."""
    if generation not in supported_generations():
        raise ValueError(f"unsupported generation: {generation}")
    return tuple(version for version in RendererVersion if get_generation(version) == generation)


def supported_families(version: RendererVersion) -> tuple[AssetFamily, ...]:
    """Return the asset families supported by a renderer version."""
    return _support.families(get_renderer(version).support_for)


def supported_categories(
    version: RendererVersion, family: AssetFamily
) -> tuple[AssetCategory, ...]:
    """Return the categories supported for a family and renderer version."""
    renderer = get_renderer(version)
    if family not in _support.families(renderer.support_for):
        raise ValueError(f"unsupported family for {version}: {family}")
    return _support.categories(renderer.support_for, family)


def plan_category_sprites(
    *,
    catalog: Catalog,
    version: RendererVersion,
    family: AssetFamily,
    category: AssetCategory,
    slug: str | None,
):
    """Yield tasks for one family-specific category."""
    renderer = get_renderer(version)
    if family not in _support.families(renderer.support_for):
        raise ValueError(f"unsupported family for {version}: {family}")
    if category not in _support.categories(renderer.support_for, family):
        raise ValueError(f"unsupported category for {version}/{family}: {category}")

    if family is AssetFamily.POKEMON:
        if not isinstance(category, PokemonCategory):
            raise ValueError(f"unsupported category for {version}/{family}: {category}")
        if slug is not None:
            pokemon = by_slug(catalog.pokemon, slug)
            yield SpriteTask(version, PokemonRequest(pokemon, category))
            return
        for pokemon in up_to(catalog.pokemon, get_generation(version)):
            request = PokemonRequest(pokemon, category)
            if _support.supports(renderer.support_for, request):
                yield SpriteTask(version, request)
        return

    if family is AssetFamily.TRAINER:
        if not isinstance(category, TrainerCategory):
            raise ValueError(f"unsupported category for {version}/{family}: {category}")
        if slug is not None:
            trainer = by_slug(catalog.trainers, slug)
            yield SpriteTask(version, TrainerRequest(trainer, category))
            return
        for trainer in up_to(catalog.trainers, get_generation(version)):
            request = TrainerRequest(trainer, category)
            if _support.supports(renderer.support_for, request):
                yield SpriteTask(version, request)
        return

    assert_never(family)


def plan_family_sprites(*, catalog: Catalog, version: RendererVersion, family: AssetFamily):
    """Yield tasks for every category in one family and version."""
    for category in supported_categories(version, family):
        yield from plan_category_sprites(
            catalog=catalog,
            version=version,
            family=family,
            category=category,
            slug=None,
        )


def plan_version_sprites(*, catalog: Catalog, version: RendererVersion):
    """Yield tasks for every family in one version."""
    for family in supported_families(version):
        yield from plan_family_sprites(catalog=catalog, version=version, family=family)


def plan_gen_sprites(*, catalog: Catalog, generation: int):
    """Yield tasks for every version in one generation."""
    for version in supported_versions(generation):
        yield from plan_version_sprites(catalog=catalog, version=version)


def plan_all_sprites(*, catalog: Catalog):
    """Yield tasks for every supported generation, version, and family."""
    for generation in supported_generations():
        yield from plan_gen_sprites(catalog=catalog, generation=generation)
