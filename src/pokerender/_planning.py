"""Turn user selections into concrete, renderable sprite tasks."""

from dataclasses import dataclass

from ._registry import renderer_spec, renderer_specs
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


def supported_generations():
    """Return the supported generations."""
    return tuple(sorted({spec.generation for spec in renderer_specs()}))


def supported_versions(generation: int):
    """Return the supported versions for a generation."""
    if generation not in supported_generations():
        raise ValueError(f"unsupported generation: {generation}")
    return tuple(spec.version for spec in renderer_specs() if spec.generation == generation)


def supported_categories(generation: int, version: str):
    """Return the categories supported by a generation/version pair."""
    if version not in supported_versions(generation):
        raise ValueError(f"unsupported version: gen{generation}/{version}")
    return renderer_spec(generation, version).renderer.categories()


def plan_category_sprites(
    *, catalog: list[Pokemon], generation: int, version: str, category: str, slug: str | None
):
    """Yield tasks for one category."""
    if category not in supported_categories(generation, version):
        raise ValueError(f"unsupported category for {version}: {category}")

    if slug is not None:
        pokemon = by_slug(catalog, slug)
        yield SpriteTask(generation, version, category, pokemon)
        return

    for pokemon in up_to(catalog, generation):
        if renderer_spec(generation, version).renderer.supports(category, pokemon):
            yield SpriteTask(generation, version, category, pokemon)


def plan_version_sprites(*, catalog: list[Pokemon], generation: int, version: str):
    """Yield tasks for every category in one version."""
    for category in supported_categories(generation, version):
        yield from plan_category_sprites(
            catalog=catalog,
            generation=generation,
            version=version,
            category=category,
            slug=None,
        )


def plan_gen_sprites(*, catalog: list[Pokemon], generation: int):
    """Yield tasks for every version and category in one generation."""
    for version in supported_versions(generation):
        yield from plan_version_sprites(catalog=catalog, generation=generation, version=version)


def plan_all_sprites(*, catalog: list[Pokemon]):
    """Yield tasks for every generation, version, and category."""
    for generation in supported_generations():
        for version in supported_versions(generation):
            yield from plan_version_sprites(catalog=catalog, generation=generation, version=version)
