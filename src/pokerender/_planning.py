"""Turn user selections into concrete, renderable sprite tasks."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import get_args, get_type_hints

from . import gen1, gen2, gen3
from .catalog import Pokemon, by_slug, up_to


@dataclass(frozen=True, slots=True)
class SpriteTask:
    """One concrete sprite to render."""

    generation: int
    version: str
    category: str
    pokemon: Pokemon

    @property
    def slug(self) -> str:
        return self.pokemon.slug

    @property
    def identity(self) -> tuple[int, str, str, str]:
        return self.generation, self.version, self.category, self.slug


def _categories_from_renderer(renderer: Callable[..., object]) -> tuple[str, ...]:
    """Extract the category literals declared by a renderer."""
    category = get_type_hints(renderer)["category"]
    return tuple(get_args(category))


def _renderer_catalog():
    """Return the supported renderer generations, versions, and categories."""
    return (
        (1, "red", _categories_from_renderer(gen1.red.render)),
        (1, "blue", _categories_from_renderer(gen1.blue.render)),
        (1, "yellow", _categories_from_renderer(gen1.yellow.render)),
        (2, "gold", _categories_from_renderer(gen2.gold.render)),
        (2, "silver", _categories_from_renderer(gen2.silver.render)),
        (2, "crystal", _categories_from_renderer(gen2.crystal.render)),
        (3, "firered-leafgreen", _categories_from_renderer(gen3.firered_leafgreen.render)),
        (3, "ruby-sapphire", _categories_from_renderer(gen3.ruby_sapphire.render)),
        (3, "emerald", _categories_from_renderer(gen3.emerald.render)),
    )


def supported_generations():
    """Return the supported generations."""
    return tuple(sorted({gen for gen, _, _ in _renderer_catalog()}))


def supported_versions(generation: int):
    """Return the supported versions for a generation."""
    if generation not in supported_generations():
        raise ValueError(f"unsupported generation: {generation}")
    return tuple(version for gen, version, _ in _renderer_catalog() if gen == generation)


def supported_categories(generation: int, version: str):
    """Return the categories supported by a generation/version pair."""
    if version not in supported_versions(generation):
        raise ValueError(f"unsupported version: gen{generation}/{version}")
    render_id = (generation, version)
    return next(cats for gen, ver, cats in _renderer_catalog() if (gen, ver) == render_id)


def plan_category_sprites(
    *,
    catalog: list[Pokemon],
    generation: int,
    version: str,
    category: str,
    slug: str | None,
) -> Iterator[SpriteTask]:
    """Yield tasks for one category."""
    if category not in supported_categories(generation, version):
        raise ValueError(f"unsupported category for {version}: {category}")

    if slug is not None:
        pokemon = by_slug(catalog, slug)
        yield SpriteTask(generation, version, category, pokemon)
        return

    for pokemon in up_to(catalog, generation):
        yield SpriteTask(generation, version, category, pokemon)


def plan_version_sprites(
    *,
    catalog: list[Pokemon],
    generation: int,
    version: str,
    slug: str | None,
) -> Iterator[SpriteTask]:
    """Yield tasks for every category in one version."""
    for category in supported_categories(generation, version):
        yield from plan_category_sprites(
            catalog=catalog,
            generation=generation,
            version=version,
            category=category,
            slug=slug,
        )


def plan_gen_sprites(
    *, catalog: list[Pokemon], generation: int, slug: str | None
) -> Iterator[SpriteTask]:
    """Yield tasks for every version and category in one generation."""
    for version in supported_versions(generation):
        yield from plan_version_sprites(
            catalog=catalog,
            generation=generation,
            version=version,
            slug=slug,
        )


def plan_all_sprites(*, catalog: list[Pokemon], slug: str | None) -> Iterator[SpriteTask]:
    """Yield tasks for every generation, version, and category."""
    for generation in supported_generations():
        yield from plan_gen_sprites(catalog=catalog, generation=generation, slug=slug)
