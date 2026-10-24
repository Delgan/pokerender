"""Access the embedded Pokémon, trainer, and item catalog."""

__all__ = [
    "Catalog",
    "CatalogEntry",
    "Item",
    "Pokemon",
    "Trainer",
    "by_slug",
    "load_catalog",
]

import json
from dataclasses import dataclass, field
from importlib.resources import files


@dataclass(frozen=True, slots=True)
class Pokemon:
    """A Pokémon entry from the embedded catalog."""

    dex_number: int | None
    species: str
    variant: str | None
    generations: list[int] = field(default_factory=list)

    @property
    def slug(self) -> str:
        """Return the Pokémon's slug."""
        return self.species if self.variant is None else f"{self.species}-{self.variant}"


@dataclass(frozen=True, slots=True)
class Trainer:
    """A trainer entry from the embedded catalog."""

    name: str
    variant: str | None
    generations: list[int] = field(default_factory=list)

    @property
    def slug(self) -> str:
        """Return the trainer's slug."""
        return self.name if self.variant is None else f"{self.name}-{self.variant}"


@dataclass(frozen=True, slots=True)
class Item:
    """An item entry from the embedded catalog."""

    name: str
    generations: list[int] = field(default_factory=list)

    @property
    def slug(self) -> str:
        """Return the item's slug."""
        return self.name


type CatalogEntry = Pokemon | Trainer | Item


@dataclass(frozen=True, slots=True)
class Catalog:
    """Pokémon, trainer, and item entries in the embedded asset catalog."""

    pokemon: list[Pokemon]
    trainers: list[Trainer]
    items: list[Item]


def load_catalog() -> Catalog:
    """Load and return the embedded asset catalog."""
    catalog = files("pokerender").joinpath("_data", "catalog.json")
    data = json.loads(catalog.read_text(encoding="utf-8"))
    return Catalog(
        pokemon=[Pokemon(**entry) for entry in data["pokemon"]],
        trainers=[Trainer(**entry) for entry in data["trainers"]],
        items=[Item(**entry) for entry in data["items"]],
    )


def by_slug[T: CatalogEntry](catalog: list[T], slug: str) -> T:
    """Return the catalog entry matching ``slug``."""
    for entry in catalog:
        if entry.slug == slug:
            return entry
    raise ValueError(f"unknown asset: {slug}")
