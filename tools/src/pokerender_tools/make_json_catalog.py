"""Build the Pokémon, trainer, and item catalogs from PokeAPI and pret game sources."""

import csv
import io
import json
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import click
import requests


def _load_pokeapi_csv(filename: str) -> list[dict[str, str]]:
    commit = "81d20919845b6a445969b9265aab5cec6b04cece"
    url = f"https://raw.githubusercontent.com/PokeAPI/pokeapi/{commit}/data/v2/csv/{filename}.csv"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return list(csv.DictReader(io.StringIO(response.text)))


def _generate_pokemon_catalog() -> Iterator[dict[str, Any]]:
    pokemon = _load_pokeapi_csv("pokemon")
    pokemon_species = _load_pokeapi_csv("pokemon_species")
    pokemon_forms = _load_pokeapi_csv("pokemon_forms")
    version_groups = _load_pokeapi_csv("version_groups")
    pokemon_dex_numbers = _load_pokeapi_csv("pokemon_dex_numbers")

    national_dex = {
        dex["species_id"]: int(dex["pokedex_number"])
        for dex in pokemon_dex_numbers
        if dex["pokedex_id"] == "1"
    }

    generation_by_version_group = {
        group["id"]: int(group["generation_id"]) for group in version_groups
    }

    pokemon_by_species = defaultdict(list)
    for mon in pokemon:
        pokemon_by_species[mon["species_id"]].append(mon)

    forms_by_pokemon = defaultdict(list)
    for form in pokemon_forms:
        version_group = form["introduced_in_version_group_id"]
        generation = generation_by_version_group.get(version_group)

        if generation is None or generation > 3:
            continue

        forms_by_pokemon[form["pokemon_id"]].append(form)

    for species in pokemon_species:
        generation = int(species["generation_id"])

        if generation > 3:
            continue

        dex_number = int(national_dex[species["id"]])

        name = species["identifier"]

        yield {
            "slug": name,
            "dex_number": dex_number,
            "species": name,
            "variant": None,
            "generations": list(range(generation, 4)),
        }

        for mon in pokemon_by_species[species["id"]]:
            for form in forms_by_pokemon[mon["id"]]:
                if mon["is_default"] == "1" and form["identifier"] == name:
                    continue

                variant = form["form_identifier"]
                if variant:
                    version = form["introduced_in_version_group_id"]
                    form_generation = generation_by_version_group[version]
                    assert variant
                    yield {
                        "slug": f"{name}-{variant}",
                        "species": name,
                        "variant": variant,
                        "dex_number": dex_number,
                        "generations": list(range(form_generation, 4)),
                    }

    # fmt: off
    spaceworld = [
        "honooguma", "borubeaa", "dainabea", "kurusu", "akua", "akueria", "mikon", "monja",
        "jaranra", "shibirefugu", "gyopin", "manboo-1", "ikari", "gurotesu", "para", "animon",
        "hinaazu", "koonya", "rinrin", "berurun", "puchikoon", "taaban", "betobebii", "pudi",
        "baririina", "tsubomitto", "bomushikaa", "kotora", "raitora", "madaamu", "norowara",
        "kyonpan", "purakkusu", "urufuman", "waaurufu", "nameeru", "riifi",
    ]
    # fmt: on

    for mon in spaceworld:
        yield {
            "slug": mon,
            "species": mon,
            "variant": None,
            "dex_number": None,
            "generations": [],
        }


def _generate_items_catalog() -> Iterator[dict[str, Any]]:
    items = _load_pokeapi_csv("items")
    item_game_indices = _load_pokeapi_csv("item_game_indices")

    generations_by_item_id = defaultdict(set)
    for row in item_game_indices:
        generation = int(row["generation_id"])
        generations_by_item_id[row["item_id"]].add(generation)

    # Fixup for 'oaks-parcel'.
    generations_by_item_id["543"] = {1, 3}

    for item in items:
        generations = sorted(gen for gen in generations_by_item_id[item["id"]] if 1 <= gen <= 3)

        if not generations:
            continue

        name = item["identifier"]
        yield {
            "slug": name,
            "generations": generations,
        }


def _generate_trainers_catalog_gen1() -> Iterator[str]:
    commit = "b6696f24b3be84fe64cf702f5a15ba40c66b7f39"
    url = f"https://api.github.com/repos/pret/pokeyellow/contents/gfx/trainers?ref={commit}"

    response = requests.get(url, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("Gen 1 response did not include a trainer sprite listing")

    overrides: dict[str, str] = {}

    for sprite in sprites:
        if not isinstance(sprite, dict) or sprite.get("type") != "file":
            continue
        filename = sprite.get("name")
        if not isinstance(filename, str) or not filename.endswith(".png"):
            continue
        name = filename.removesuffix(".png").replace("_", "-")
        name = overrides.get(name, name)
        assert isinstance(name, str)
        yield name


def _generate_trainers_catalog_gen2() -> Iterator[str]:
    commit = "7a7881d0d62e0ddbd82dcf10e7116807487ac651"
    url = f"https://api.github.com/repos/pret/pokecrystal/contents/gfx/trainers?ref={commit}"

    response = requests.get(url, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("Gen 2 response did not include a trainer sprite listing")

    overrides: dict[str, str] = {
        "blackbelt-t": "black-belt",
        "blaine": "leader-blaine",
        "brock": "leader-brock",
        "bruno": "elite-four-bruno",
        "champion": "elite-four-lance",
        "champion-rival": "blue-champion",
        "cooltrainer-f": "cool-trainer-f",
        "cooltrainer-m": "cool-trainer-m",
        "erika": "leader-erika",
        "fisher": "fisherman",
        "grunt-f": "rocket-grunt-f",
        "grunt-m": "rocket-grunt-m",
        "koga": "leader-koga",
        "lt-surge": "leader-lt-surge",
        "misty": "leader-misty",
        "oak": "professor-oak",
        "psychic-t": "psychic-m",
        "rival-early": "blue-early",
        "rival-late": "blue-late",
        "rival1": "silver-early",
        "rival2": "silver-late",
        "sabrina": "leader-sabrina",
        "schoolboy": "school-kid-m",
        "steven": "champion-steven",
    }

    for sprite in sprites:
        if not isinstance(sprite, dict) or sprite.get("type") != "file":
            continue
        filename = sprite.get("name")
        if not isinstance(filename, str) or not filename.endswith(".png"):
            continue
        name = filename.removesuffix(".png").replace("_", "-")
        name = overrides.get(name, name)
        assert isinstance(name, str)
        yield name

    yield "silver"


def _generate_trainers_catalog_gen3() -> Iterator[str]:
    commit = "5eff78649e7170a877b961ef0b3da13b81a16038"
    url = f"https://api.github.com/repos/pret/pokeemerald/contents/graphics/trainers/front_pics?ref={commit}"

    response = requests.get(url, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("Gen 3 response did not include a trainer sprite listing")

    overrides: dict[str, str] = {
        "champion-rival": "blue-champion",
        "cooltrainer-f": "cool-trainer-f",
        "cooltrainer-m": "cool-trainer-m",
        "magma-admin": "magma-admin-m",
        "rival-early": "blue-early",
        "rival-late": "blue-late",
        "steven": "champion-steven",
    }

    for sprite in sprites:
        if not isinstance(sprite, dict) or sprite.get("type") != "file":
            continue
        filename = sprite.get("name")
        if not isinstance(filename, str) or not filename.endswith(".png"):
            continue
        name = filename.removesuffix(".png").replace("_", "-")
        name = overrides.get(name, name)
        assert isinstance(name, str)
        yield name

    for name in ("blue", "magma-admin-f", "leader-wallace"):
        yield name


def _generate_trainers_catalog() -> Iterator[dict[str, Any]]:
    gen1_trainers = set(_generate_trainers_catalog_gen1())
    gen2_trainers = set(_generate_trainers_catalog_gen2()) - gen1_trainers
    gen3_trainers = set(_generate_trainers_catalog_gen3()) - gen1_trainers - gen2_trainers

    for name in sorted(gen1_trainers):
        yield {"slug": name, "generations": [1]}

    for name in sorted(gen2_trainers):
        yield {"slug": name, "generations": [2]}

    for name in sorted(gen3_trainers):
        yield {"slug": name, "generations": [3]}


def make_json_catalog(destination: Path) -> None:
    """Write the Pokémon, trainer, and item catalogs from supported game sources."""
    catalog = {
        "pokemon": list(_generate_pokemon_catalog()),
        "trainers": list(_generate_trainers_catalog()),
        "items": list(_generate_items_catalog()),
    }
    destination.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


@click.command(name="make-json-catalog")
@click.argument(
    "destination",
    type=click.Path(dir_okay=False, path_type=Path),
)
def command(destination: Path) -> None:
    """Build the JSON catalog that references all supported sprites."""
    try:
        make_json_catalog(destination)
    except (OSError, ValueError, requests.RequestException) as error:
        raise click.ClickException(str(error)) from error
