"""Build the Pokémon, trainer, and item catalogs from PokeAPI and pret game sources."""

import csv
import io
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import click
import requests

_POKEAPI_COMMIT = "81d20919845b6a445969b9265aab5cec6b04cece"
_POKEAPI_CSV_URL = (
    f"https://raw.githubusercontent.com/PokeAPI/pokeapi/{_POKEAPI_COMMIT}/data/v2/csv"
)
_POKEEMERALD_COMMIT = "5eff78649e7170a877b961ef0b3da13b81a16038"
_POKEFIRERED_COMMIT = "c75f352304d529f6ba92d4f74b9cf8b5c3810788"
_POKECRYSTAL_COMMIT = "7a7881d0d62e0ddbd82dcf10e7116807487ac651"
_POKEGOLD_SPACEWORLD_COMMIT = "29e349ae10601714b11c6cc4fc8a962356c2a5d3"
_SPACEWORLD_POKEMON_URL = (
    "https://api.github.com/repos/pret/pokegold-spaceworld/contents/"
    f"gfx/pokemon?ref={_POKEGOLD_SPACEWORLD_COMMIT}"
)
_SPACEWORLD_TRAINER_URL = (
    "https://api.github.com/repos/pret/pokegold-spaceworld/contents/"
    f"gfx/trainer?ref={_POKEGOLD_SPACEWORLD_COMMIT}"
)
_SPACEWORLD_NON_POKEMON_GFX_NAMES = {"egg"}
_SPACEWORLD_NON_TRAINER_GFX_NAMES = {"oldman_back", "protagonist_back"}
_SPACEWORLD_SLUG_ALIASES = {"mrmime": "mr-mime"}
_SPACEWORLD_TRAINER_SLUG_ALIASES = {
    "akane": "whitney",
    "blackbelt": "black-belt",
    "bug-catcher-boy": "bug-catcher",
    "enoki": "morty",
    "fisher": "fisherman",
    "hayato": "falkner",
    "kimonogirl": "kimono-girl",
    "mikan": "jasmine",
    "oak": "professor-oak",
    "professional-f": "cool-trainer-f",
    "professional-m": "cool-trainer-m",
    "rival": "silver",
    "rocket-m": "rocket-grunt-m",
    "schoolboy": "school-kid-m",
    "supernerd": "super-nerd",
    "tsukushi": "bugsy",
}
_TRAINER_SOURCE_URLS = {
    "rse": (
        "https://api.github.com/repos/pret/pokeemerald/contents/"
        f"graphics/trainers/front_pics?ref={_POKEEMERALD_COMMIT}"
    ),
    "frlg": (
        "https://api.github.com/repos/pret/pokefirered/contents/"
        f"graphics/trainers/front_pics?ref={_POKEFIRERED_COMMIT}"
    ),
}
_GEN2_TRAINER_SOURCE_URL = (
    f"https://api.github.com/repos/pret/pokecrystal/contents/gfx/trainers?ref={_POKECRYSTAL_COMMIT}"
)
_TRAINER_SLUG_ALIASES = {
    "champion-rival": "blue-champion",
    "cooltrainer-f": "cool-trainer-f",
    "cooltrainer-m": "cool-trainer-m",
    "rival-early": "blue-early",
    "rival-late": "blue-late",
    "steven": "champion-steven",
}
_GEN2_TRAINER_SLUG_ALIASES = {
    "blackbelt-t": "black-belt",
    "blaine": "leader-blaine",
    "brock": "leader-brock",
    "bruno": "elite-four-bruno",
    "champion": "elite-four-lance",
    "erika": "leader-erika",
    "fisher": "fisherman",
    "grunt-f": "rocket-grunt-f",
    "grunt-m": "rocket-grunt-m",
    "koga": "leader-koga",
    "lt-surge": "leader-lt-surge",
    "misty": "leader-misty",
    "oak": "professor-oak",
    "psychic-t": "psychic-m",
    "rival1": "silver-early",
    "rival2": "silver-late",
    "sabrina": "leader-sabrina",
    "schoolboy": "school-kid-m",
}
_ITEM_GENERATION_OVERRIDES = {"oaks-parcel": (1, 3)}


def _csv_rows(filename: str) -> list[dict[str, str]]:
    response = requests.get(f"{_POKEAPI_CSV_URL}/{filename}.csv", timeout=30)
    response.raise_for_status()
    return list(csv.DictReader(io.StringIO(response.text)))


def _form_generation(
    form: dict[str, str],
    version_group_generations: dict[str, int],
) -> int | None:
    version_group_id = form["introduced_in_version_group_id"]
    if not version_group_id:
        return None
    return version_group_generations.get(version_group_id)


def _iter_species() -> Iterator[tuple[dict[str, Any], list[dict[str, Any]]]]:
    species_rows = _csv_rows("pokemon_species")
    dex_numbers = {
        row["species_id"]: int(row["pokedex_number"])
        for row in _csv_rows("pokemon_dex_numbers")
        if row["pokedex_id"] == "1"
    }
    pokemon_by_id = {row["id"]: row for row in _csv_rows("pokemon")}
    forms_by_pokemon: dict[str, list[dict[str, str]]] = {}
    for form in _csv_rows("pokemon_forms"):
        forms_by_pokemon.setdefault(form["pokemon_id"], []).append(form)
    varieties_by_species: dict[str, list[dict[str, Any]]] = {}
    for pokemon in pokemon_by_id.values():
        varieties_by_species.setdefault(pokemon["species_id"], []).append(
            {
                "pokemon": pokemon,
                "forms": forms_by_pokemon.get(pokemon["id"], []),
            }
        )

    for species in species_rows:
        dex_number = dex_numbers.get(species["id"])
        generation = int(species["generation_id"])
        if dex_number is None:
            continue
        yield (
            {
                "name": species["identifier"],
                "dex_number": dex_number,
                "generation": generation,
            },
            varieties_by_species.get(species["id"], []),
        )


def _spaceworld_slug(name: str) -> str:
    """Normalize a Spaceworld graphics directory to a catalog slug."""
    slug = name.replace("_", "-")
    return _SPACEWORLD_SLUG_ALIASES.get(slug, slug)


def _spaceworld_pokemon() -> list[str]:
    """Return Pokémon slugs represented in the Spaceworld 1997 graphics."""
    response = requests.get(_SPACEWORLD_POKEMON_URL, timeout=30)
    response.raise_for_status()
    graphics = response.json()
    if not isinstance(graphics, list):
        raise ValueError("Spaceworld response did not include a Pokémon graphics listing")

    return sorted(
        {
            _spaceworld_slug(name)
            for graphic in graphics
            if isinstance(graphic, dict)
            and graphic.get("type") == "dir"
            and isinstance(name := graphic.get("name"), str)
            and name not in _SPACEWORLD_NON_POKEMON_GFX_NAMES
        }
    )


def _trainers() -> list[dict[str, Any]]:
    """Build trainer slugs, their earliest supported generation, and game versions."""
    generation_by_slug: dict[str, int] = {}
    versions_by_slug: dict[str, set[str]] = {}
    prototype_by_slug: dict[str, bool] = {}

    def add_sprite(
        slug: str,
        generation: int,
        versions: tuple[str, ...],
        is_prototype: bool = False,
    ) -> None:
        generation_by_slug[slug] = min(generation_by_slug.get(slug, generation), generation)
        versions_by_slug.setdefault(slug, set()).update(versions)
        prototype_by_slug[slug] = prototype_by_slug.get(slug, True) and is_prototype

    for version, url in _TRAINER_SOURCE_URLS.items():
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        sprites = response.json()
        if not isinstance(sprites, list):
            raise ValueError(f"{version} response did not include a trainer sprite listing")

        for sprite in sprites:
            if not isinstance(sprite, dict) or sprite.get("type") != "file":
                continue
            filename = sprite.get("name")
            if not isinstance(filename, str) or not filename.endswith(".png"):
                continue
            sprite_name = filename.removesuffix(".png")
            if version == "rse" and sprite_name == "magma_admin":
                sprite_name = "magma_admin_m"
            if version == "frlg":
                if not sprite_name.endswith("_front_pic"):
                    continue
                sprite_name = sprite_name.removesuffix("_front_pic")
                if sprite_name.startswith("ruby_sapphire_"):
                    sprite_name = sprite_name.removeprefix("ruby_sapphire_")
                if sprite_name.startswith("rs_"):
                    continue
            slug = sprite_name.replace("_", "-")
            slug = _TRAINER_SLUG_ALIASES.get(slug, slug)
            if slug.startswith("ruby-sapphire-") or slug.endswith("-rs"):
                continue
            add_sprite(slug, 3, (version,))

    response = requests.get(_GEN2_TRAINER_SOURCE_URL, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("crystal response did not include a trainer sprite listing")

    for sprite in sprites:
        if not isinstance(sprite, dict) or sprite.get("type") != "file":
            continue
        filename = sprite.get("name")
        if not isinstance(filename, str) or not filename.endswith(".png"):
            continue
        slug = filename.removesuffix(".png").replace("_", "-")
        slug = _TRAINER_SLUG_ALIASES.get(slug, slug)
        slug = _GEN2_TRAINER_SLUG_ALIASES.get(slug, slug)
        add_sprite(slug, 2, ("gsc",))

    # Expose base character slugs alongside the stage-specific rival sprites.
    add_sprite("blue", 3, ("frlg",))
    add_sprite("silver", 2, ("gsc",))

    # Ruby/Sapphire has sprites absent from Emerald's listing.
    add_sprite("magma-admin-f", 3, ("rse",))
    add_sprite("leader-wallace", 3, ("rse",))

    response = requests.get(_SPACEWORLD_TRAINER_URL, timeout=30)
    response.raise_for_status()
    sprites = response.json()
    if not isinstance(sprites, list):
        raise ValueError("Spaceworld response did not include a trainer sprite listing")

    for sprite in sprites:
        if not isinstance(sprite, dict) or sprite.get("type") != "file":
            continue
        filename = sprite.get("name")
        if not isinstance(filename, str) or not filename.endswith(".png"):
            continue
        source_name = filename.removesuffix(".png")
        if source_name in _SPACEWORLD_NON_TRAINER_GFX_NAMES:
            continue
        slug = source_name.replace("_", "-")
        slug = _SPACEWORLD_TRAINER_SLUG_ALIASES.get(slug, slug)
        add_sprite(slug, 2, ("sw97",), is_prototype=slug not in generation_by_slug)

    entries = []
    for slug in sorted(generation_by_slug):
        entry = {
            "slug": slug,
            "generation": generation_by_slug[slug],
            "versions": sorted(versions_by_slug[slug]),
        }
        if prototype_by_slug[slug]:
            entry["is_prototype"] = True
        entries.append(entry)
    return entries


def _items() -> list[dict[str, Any]]:
    """Build item generation hints from PokeAPI game indices and known data fixes."""
    items = _csv_rows("items")
    generations_by_item_id: dict[str, set[int]] = {}
    for row in _csv_rows("item_game_indices"):
        generation = int(row["generation_id"])
        if 1 <= generation <= 3:
            generations_by_item_id.setdefault(row["item_id"], set()).add(generation)

    entries = []
    for item in items:
        generations = generations_by_item_id.get(item["id"], set()).copy()
        generations.update(_ITEM_GENERATION_OVERRIDES.get(item["identifier"], ()))
        if not generations:
            continue
        entries.append({"slug": item["identifier"], "generations": sorted(generations)})
    return sorted(entries, key=lambda entry: entry["slug"])


def _catalog_entries(
    species: dict[str, Any],
    varieties: list[dict[str, Any]],
    version_group_generations: dict[str, int],
) -> Iterator[dict[str, Any]]:
    dex_number = species["dex_number"]
    species_generation = species["generation"]
    if species_generation > 3:
        return

    for variety in varieties:
        pokemon = variety["pokemon"]
        if pokemon["is_default"] == "1":
            yield {
                "slug": species["name"],
                "dex_number": dex_number,
                "species": species["name"],
                "variant": None,
                "generation": species_generation,
            }

        for form in variety["forms"]:
            form_generation = _form_generation(form, version_group_generations)
            if form_generation is None or form_generation > 3:
                continue

            slug = form["identifier"]
            if pokemon["is_default"] == "1" and slug == species["name"]:
                continue

            variant = form["form_identifier"]
            if not variant and slug.startswith(f"{species['name']}-"):
                variant = slug.removeprefix(f"{species['name']}-")

            yield {
                "slug": slug,
                "dex_number": dex_number,
                "species": species["name"],
                "variant": variant or None,
                "generation": form_generation,
            }


def make_json_catalog(destination: Path) -> None:
    """Write the Pokémon, trainer, and item catalogs from supported game sources."""
    entries: list[dict[str, Any]] = []
    trainers = _trainers()
    items = _items()
    seen_slugs: set[str] = set()

    version_group_generations = {
        row["id"]: int(row["generation_id"]) for row in _csv_rows("version_groups")
    }
    species_data = list(_iter_species())

    official_gen1_and_2_slugs: set[str] = set()
    for current_species, varieties in species_data:
        for entry in _catalog_entries(
            current_species,
            varieties,
            version_group_generations,
        ):
            if entry["generation"] <= 2:
                official_gen1_and_2_slugs.add(entry["slug"])
            if entry["slug"] not in seen_slugs:
                entries.append(entry)
                seen_slugs.add(entry["slug"])

    # The Spaceworld source has one directory per Unown glyph.  Compare its
    # normalized directory names against all Gen 1/2 PokeAPI catalog slugs,
    # rather than only species names, so those official forms are not added as
    # prototype species.
    for slug in _spaceworld_pokemon():
        if slug in official_gen1_and_2_slugs:
            continue
        entries.append(
            {
                "slug": slug,
                "dex_number": 0,
                "species": slug,
                "variant": None,
                "generation": 2,
                "is_prototype": True,
            }
        )

    # Prototype Pokémon have no National Dex number.  Keep their sentinel value
    # while presenting them after the official Pokédex entries.
    entries.sort(
        key=lambda entry: (
            entry.get("is_prototype", False),
            entry["dex_number"],
            entry["slug"],
        )
    )
    catalog = {"pokemon": entries, "trainers": trainers, "items": items}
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
