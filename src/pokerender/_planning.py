"""Turn user selections into concrete, renderable sprite tasks."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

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


class _Renderer(Protocol):
    """Interface implemented by each game-version renderer module."""

    def categories(self) -> tuple[str, ...]:
        """Return the sprite categories provided by the renderer."""
        ...

    def supports(self, category: str, pokemon: Pokemon) -> bool:
        """Return whether the renderer provides a requested sprite."""
        ...


def _renderer_catalog() -> dict[tuple[int, str], _Renderer]:
    """Return the supported generation/version renderers."""
    return {
        (1, "red"): gen1.red,
        (1, "blue"): gen1.blue,
        (1, "yellow"): gen1.yellow,
        (2, "gold"): gen2.gold,
        (2, "silver"): gen2.silver,
        (2, "crystal"): gen2.crystal,
        (3, "firered-leafgreen"): gen3.firered_leafgreen,
        (3, "ruby-sapphire"): gen3.ruby_sapphire,
        (3, "emerald"): gen3.emerald,
    }


def supported_generations():
    """Return the supported generations."""
    return tuple(sorted({gen for gen, _ in _renderer_catalog()}))


def supported_versions(generation: int):
    """Return the supported versions for a generation."""
    if generation not in supported_generations():
        raise ValueError(f"unsupported generation: {generation}")
    return tuple(version for gen, version in _renderer_catalog() if gen == generation)


def supported_categories(generation: int, version: str):
    """Return the categories supported by a generation/version pair."""
    if version not in supported_versions(generation):
        raise ValueError(f"unsupported version: gen{generation}/{version}")
    return _renderer_catalog()[(generation, version)].categories()


def plan_category_sprites(
    *, catalog: list[Pokemon], generation: int, version: str, category: str, slug: str | None
) -> Iterator[SpriteTask]:
    """Yield tasks for one category."""
    if category not in supported_categories(generation, version):
        raise ValueError(f"unsupported category for {version}: {category}")

    if slug is not None:
        pokemon = by_slug(catalog, slug)
        yield SpriteTask(generation, version, category, pokemon)
        return

    for pokemon in up_to(catalog, generation):
        if _renderer_catalog()[(generation, version)].supports(category, pokemon):
            yield SpriteTask(generation, version, category, pokemon)


def plan_version_sprites(
    *, catalog: list[Pokemon], generation: int, version: str, slug: str | None
) -> Iterator[SpriteTask]:
    """Yield tasks for every category in one version."""
    for category in supported_categories(generation, version):
        yield from plan_category_sprites(
            catalog=catalog, generation=generation, version=version, category=category, slug=slug
        )


def plan_gen_sprites(
    *, catalog: list[Pokemon], generation: int, slug: str | None
) -> Iterator[SpriteTask]:
    """Yield tasks for every version and category in one generation."""
    for version in supported_versions(generation):
        yield from plan_version_sprites(
            catalog=catalog, generation=generation, version=version, slug=slug
        )


def plan_all_sprites(*, catalog: list[Pokemon], slug: str | None) -> Iterator[SpriteTask]:
    """Yield tasks for every generation, version, and category."""
    for generation in supported_generations():
        for version in supported_versions(generation):
            yield from plan_version_sprites(
                catalog=catalog, generation=generation, version=version, slug=slug
            )
