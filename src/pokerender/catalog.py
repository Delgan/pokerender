"""Access the embedded Pokémon catalog."""

import json
from importlib.resources import files
from typing import Any


def load_pokemon_catalog() -> dict[str, Any]:
    """Load and return the embedded Pokémon catalog."""
    catalog = files("pokerender").joinpath("data", "catalog.json")
    return json.loads(catalog.read_text(encoding="utf-8"))
