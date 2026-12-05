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

        if generation is None or generation > 4:
            continue

        forms_by_pokemon[form["pokemon_id"]].append(form)

    for species in pokemon_species:
        generation = int(species["generation_id"])

        if generation > 4:
            continue

        dex_number = int(national_dex[species["id"]])

        name = species["identifier"]

        yield {
            "dex_number": dex_number,
            "species": name,
            "variant": None,
            "generations": list(range(generation, 5)),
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
                        "species": name,
                        "variant": variant,
                        "dex_number": dex_number,
                        "generations": list(range(form_generation, 5)),
                    }

        # Gen 4 is the first generation with gender-specific sprite differences.
        # Eevee's female-specific appearance was added later, in Let's Go.
        if species["has_gender_differences"] == "1" and name != "eevee":
            yield {
                "species": name,
                "variant": "female",
                "dex_number": dex_number,
                "generations": [4],
            }

    spaceworld = [
        "honooguma", "borubeaa", "dainabea", "kurusu", "akua", "akueria", "mikon", "monja",
        "jaranra", "shibirefugu", "gyopin", "manboo-1", "ikari", "gurotesu", "para", "animon",
        "hinaazu", "koonya", "rinrin", "berurun", "puchikoon", "taaban", "betobebii", "pudi",
        "baririina", "tsubomitto", "bomushikaa", "kotora", "raitora", "madaamu", "norowara",
        "kyonpan", "purakkusu", "urufuman", "waaurufu", "nameeru", "riifi",
    ]  # fmt: skip

    for mon in spaceworld:
        yield {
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
            "name": name,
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

    overrides: dict[str, str] = {
        "agatha": "elite-four-agatha",
        "birdkeeper": "bird-keeper",
        "blackbelt": "black-belt",
        "blaine": "leader-blaine",
        "brock": "leader-brock",
        "bruno": "elite-four-bruno",
        "bugcatcher": "bug-catcher",
        "cooltrainerf": "cool-trainer-f",
        "cooltrainerm": "cool-trainer-m",
        "cueball": "cue-ball",
        "erika": "leader-erika",
        "fisher": "fisherman",
        "giovanni": "leader-giovanni",
        "lance": "elite-four-lance",
        "lorelei": "elite-four-lorelei",
        "lt.surge": "leader-lt-surge",
        "misty": "leader-misty",
        "prof.oak": "professor-oak",
        "psychic": "psychic-m",
        "rival1": "blue-early",
        "rival2": "blue-late",
        "rival3": "blue-champion",
        "rocket": "rocket-grunt-m",
        "sabrina": "leader-sabrina",
        "supernerd": "super-nerd",
        "swimmer": "swimmer-m",
        "jessiejames": "jessie-and-james",
        "jr.trainerf": "jr-trainer-f",
        "jr.trainerm": "jr-trainer-m",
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

    yield "blue"
    yield "red"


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
        "bugsy": "leader-bugsy",
        "champion": "elite-four-lance",
        "champion-rival": "blue-champion",
        "chuck": "leader-chuck",
        "clair": "leader-clair",
        "cooltrainer-f": "cool-trainer-f",
        "cooltrainer-m": "cool-trainer-m",
        "erika": "leader-erika",
        "falkner": "leader-falkner",
        "fisher": "fisherman",
        "grunt-f": "rocket-grunt-f",
        "grunt-m": "rocket-grunt-m",
        "jasmine": "leader-jasmine",
        "karen": "elite-four-karen",
        "lt-surge": "leader-lt-surge",
        "morty": "leader-morty",
        "misty": "leader-misty",
        "oak": "professor-oak",
        "pryce": "leader-pryce",
        "psychic-t": "psychic-m",
        "rival-early": "blue-early",
        "rival-late": "blue-late",
        "rival1": "silver-early",
        "rival2": "silver-late",
        "sabrina": "leader-sabrina",
        "schoolboy": "school-kid-m",
        "whitney": "leader-whitney",
        "will": "elite-four-will",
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
    yield "ethan"
    yield "kris"


def _generate_trainers_catalog_gen3() -> Iterator[str]:
    commit = "5eff78649e7170a877b961ef0b3da13b81a16038"
    url = f"https://api.github.com/repos/pret/pokeemerald/contents/graphics/trainers/front_pics?ref={commit}"

    response = requests.get(url, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("Gen 3 response did not include a trainer sprite listing")

    overrides: dict[str, str] = {
        "brendan-rs": "brendan",
        "champion-rival": "blue-champion",
        "champion-wallace": "wallace",
        "cooltrainer-f": "cool-trainer-f",
        "cooltrainer-m": "cool-trainer-m",
        "magma-admin": "magma-admin-m",
        "may-rs": "may",
        "rival-early": "blue-early",
        "rival-late": "blue-late",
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

    for name in (
        "bill",
        "cool-couple",
        "crush-girl",
        "crush-kin",
        "daisy",
        "magma-admin-f",
        "mr-fuji",
        "leader-wallace",
        "painter",
        "professor-birch",
    ):
        yield name


def _normalize_trainer_slug(name: str) -> str:
    name = {"aqua-leader-archie": "archie", "magma-leader-maxie": "maxie"}.get(name, name)
    for prefix in ("leader-", "elite-four-"):
        name = name.removeprefix(prefix)
    return {
        "jr-trainer-m": "camper",
        "jr-trainer-f": "picnicker",
        "arena-tycoon-greta": "greta",
        "dome-ace-tucker": "tucker",
        "factory-head-noland": "noland",
        "palace-maven-spenser": "spenser",
        "pike-queen-lucy": "lucy",
        "pyramid-king-brandon": "brandon",
        "salon-maiden-anabel": "anabel",
    }.get(name, name)


def _generate_sw97_trainers_catalog() -> Iterator[dict[str, Any]]:
    for name, variant in (
        ("teacher-f", None),
        ("teacher-m", None),
        ("blue", "placeholder"),
        ("bug-catcher", "placeholder"),
        ("fledgling", None),
        ("super-nerd", "placeholder"),
        ("kurt", None),
        ("camper", "placeholder"),
        ("soldier", None),
        ("sportsman", None),
        ("pokemaniac", "placeholder"),
    ):
        yield {
            "name": name,
            "variant": variant,
            "generations": [],
        }


def _generate_sw99_trainers_catalog() -> Iterator[dict[str, Any]]:
    yield {
        "name": "blaine",
        "variant": "placeholder",
        "generations": [],
    }


def _generate_trainers_catalog() -> Iterator[dict[str, Any]]:
    generations_by_trainer: dict[str, set[int]] = defaultdict(set)
    for generation, trainers in (
        (1, _generate_trainers_catalog_gen1()),
        (2, _generate_trainers_catalog_gen2()),
        (3, _generate_trainers_catalog_gen3()),
    ):
        for name in trainers:
            generations_by_trainer[_normalize_trainer_slug(name)].add(generation)

    for slug, generations in sorted(generations_by_trainer.items()):
        name, separator, variant = slug.partition("-")
        if name not in {"blue", "silver"} or not separator:
            name, variant = slug, None
        yield {
            "name": name,
            "variant": variant,
            "generations": sorted(generations),
        }

    yield from _generate_sw97_trainers_catalog()
    yield from _generate_sw99_trainers_catalog()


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
