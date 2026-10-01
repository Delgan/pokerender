"""Access the embedded Pokémon catalog."""

import json
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.resources import files


@dataclass(frozen=True, slots=True)
class Pokemon:
    """A Pokémon entry from the embedded catalog."""

    slug: str
    dex_number: int
    species: str
    variant: str | None
    generation: int


@dataclass(frozen=True, slots=True)
class Catalog:
    """Family-specific entries in the embedded asset catalog."""

    pokemon: list[Pokemon]


def load_catalog() -> Catalog:
    """Load and return the embedded asset catalog."""
    catalog = files("pokerender").joinpath("data", "catalog.json")
    entries = json.loads(catalog.read_text(encoding="utf-8"))["pokemon"]
    return Catalog(pokemon=[Pokemon(**entry) for entry in entries])


def by_slug(catalog: list[Pokemon], slug: str) -> Pokemon:
    """Return the catalog entry matching ``slug``."""
    for entry in catalog:
        if entry.slug == slug:
            return entry
    raise ValueError(f"unknown Pokémon: {slug}")


def up_to(catalog: list[Pokemon], generation: int) -> Iterator[Pokemon]:
    """Yield catalog entries available up to and including a generation."""
    for entry in catalog:
        if entry.generation <= generation:
            yield entry
