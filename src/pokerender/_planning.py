"""Turn user selections into concrete, renderable sprite tasks."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath

from ._registry import RendererVersion, get_generation, get_renderer
from .catalog import Pokemon, by_slug, up_to


@dataclass(frozen=True, slots=True)
class SpriteTask:
    """One concrete sprite to render."""

    version: RendererVersion
    category: str
    pokemon: Pokemon

    @property
    def generation(self) -> int:
        """Return the generation containing this task's renderer."""
        return get_generation(self.version)

    @property
    def slug(self) -> str:
        return self.pokemon.slug

    @property
    def identity(self) -> tuple[RendererVersion, str, str]:
        return self.version, self.category, self.slug

    @property
    def path(self) -> str:
        """Return the task's canonical path used by selection filters."""
        return f"gen{self.generation}/{self.version.slug}/{self.category}/{self.slug}"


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


def supported_categories(version: RendererVersion) -> tuple[str, ...]:
    """Return the categories supported by a renderer version."""
    return get_renderer(version).categories()


def plan_category_sprites(
    *,
    catalog: list[Pokemon],
    version: RendererVersion,
    category: str,
    slug: str | None,
):
    """Yield tasks for one category."""
    renderer = get_renderer(version)
    if category not in renderer.categories():
        raise ValueError(f"unsupported category for {version.slug}: {category}")

    if slug is not None:
        pokemon = by_slug(catalog, slug)
        yield SpriteTask(version, category, pokemon)
        return

    for pokemon in up_to(catalog, get_generation(version)):
        if renderer.supports(category, pokemon):
            yield SpriteTask(version, category, pokemon)


def plan_version_sprites(*, catalog: list[Pokemon], version: RendererVersion):
    """Yield tasks for every category in one version."""
    for category in supported_categories(version):
        yield from plan_category_sprites(
            catalog=catalog,
            version=version,
            category=category,
            slug=None,
        )


def plan_gen_sprites(*, catalog: list[Pokemon], generation: int):
    """Yield tasks for every version and category in one generation."""
    for version in supported_versions(generation):
        yield from plan_version_sprites(catalog=catalog, version=version)


def plan_all_sprites(*, catalog: list[Pokemon]):
    """Yield tasks for every generation, version, and category."""
    for generation in supported_generations():
        yield from plan_gen_sprites(catalog=catalog, generation=generation)
