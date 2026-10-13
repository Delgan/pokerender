"""Access the embedded Pokémon and trainer catalog."""

__all__ = ["Catalog", "Pokemon", "Trainer", "by_slug", "load_catalog", "up_to"]

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from importlib.resources import files
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Pokemon:
    """A Pokémon entry from the embedded catalog."""

    slug: str
    dex_number: int
    species: str
    variant: str | None
    generation: int
    is_prototype: bool = False


@dataclass(frozen=True, slots=True)
class Trainer:
    """A trainer entry from the embedded catalog."""

    slug: str
    generation: int
    versions: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Catalog:
    """Pokémon and trainer entries in the embedded asset catalog."""

    pokemon: list[Pokemon]
    trainers: list[Trainer] = field(default_factory=list)


def load_catalog() -> Catalog:
    """Load and return the embedded asset catalog."""
    catalog = files("pokerender").joinpath("_data", "catalog.json")
    data = json.loads(catalog.read_text(encoding="utf-8"))
    return Catalog(
        pokemon=[Pokemon(**entry) for entry in data["pokemon"]],
        trainers=[Trainer(**entry) for entry in data["trainers"]],
    )


class _CatalogEntry(Protocol):
    @property
    def slug(self) -> str: ...

    @property
    def generation(self) -> int: ...


def by_slug[T: _CatalogEntry](catalog: list[T], slug: str) -> T:
    """Return the catalog entry matching ``slug``."""
    for entry in catalog:
        if entry.slug == slug:
            return entry
    raise ValueError(f"unknown asset: {slug}")


def up_to[T: _CatalogEntry](catalog: list[T], generation: int) -> Iterator[T]:
    """Yield assets available up to and including a generation."""
    for entry in catalog:
        if entry.generation <= generation:
            yield entry
