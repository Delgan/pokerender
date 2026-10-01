"""Build the Pokémon catalog from PokeAPI and trainer sprites from pokeemerald."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import click
import requests
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
)

_POKEAPI_URL = "https://pokeapi.co/api/v2"
_POKEEMERALD_COMMIT = "5eff78649e7170a877b961ef0b3da13b81a16038"
_POKEFIRERED_COMMIT = "c75f352304d529f6ba92d4f74b9cf8b5c3810788"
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
_TRAINER_SLUG_ALIASES = {
    "cooltrainer-f": "cool-trainer-f",
    "cooltrainer-m": "cool-trainer-m",
}
_GENERATIONS = {
    "generation-i": 1,
    "generation-ii": 2,
    "generation-iii": 3,
    "generation-iv": 4,
    "generation-v": 5,
    "generation-vi": 6,
    "generation-vii": 7,
    "generation-viii": 8,
    "generation-ix": 9,
}


def _get_json(url: str) -> dict[str, Any]:
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def _generation_number(name: str) -> int | None:
    return _GENERATIONS.get(name)


def _national_dex_number(species: dict[str, Any]) -> int | None:
    for entry in species["pokedex_numbers"]:
        if entry["pokedex"]["name"] == "national":
            return entry["entry_number"]
    return None


def _version_group_generations() -> dict[str, int | None]:
    listing = _get_json(f"{_POKEAPI_URL}/version-group?limit=1000&offset=0")
    generations = {}
    for result in listing["results"]:
        version_group = _get_json(result["url"])
        generations[result["url"]] = _generation_number(version_group["generation"]["name"])
    return generations


def _form_generation(
    form: dict[str, Any],
    version_group_generations: dict[str, int | None],
) -> int | None:
    version_group = form.get("version_group")
    if version_group is None:
        return None
    return version_group_generations.get(version_group["url"])


def _iter_species(max_dex_number: int) -> Iterator[dict[str, Any]]:
    listing = _get_json(f"{_POKEAPI_URL}/pokemon-species?limit={max_dex_number}&offset=0")
    yield from (_get_json(result["url"]) for result in listing["results"])


def _trainers() -> list[dict[str, Any]]:
    """Build Gen 3 trainer slugs and their supported game versions."""
    versions_by_slug: dict[str, set[str]] = {}
    for version, url in _TRAINER_SOURCE_URLS.items():
        response = requests.get(
            url,
            headers={"User-Agent": "pokerender-tools/0.1"},
            timeout=30,
        )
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
            if version == "frlg":
                if not sprite_name.endswith("_front_pic"):
                    continue
                sprite_name = sprite_name.removesuffix("_front_pic")
                if sprite_name.startswith("rs_"):
                    continue
            slug = sprite_name.replace("_", "-")
            slug = _TRAINER_SLUG_ALIASES.get(slug, slug)
            if slug.startswith("ruby-sapphire-") or slug.endswith("-rs"):
                continue
            versions_by_slug.setdefault(slug, set()).add(version)

    return [
        {
            "slug": slug,
            "generation": 3,
            "versions": sorted(versions),
        }
        for slug, versions in sorted(versions_by_slug.items())
    ]


def _catalog_entries(
    species: dict[str, Any],
    variety: dict[str, Any],
    version_group_generations: dict[str, int | None],
) -> Iterator[dict[str, Any]]:
    dex_number = _national_dex_number(species)
    species_generation = _generation_number(species["generation"]["name"])
    if dex_number is None or species_generation is None:
        return

    pokemon = _get_json(variety["pokemon"]["url"])
    if variety["is_default"] and species_generation <= 3:
        yield {
            "slug": species["name"],
            "dex_number": dex_number,
            "species": species["name"],
            "variant": None,
            "generation": species_generation,
        }

    for form_reference in pokemon["forms"]:
        form = _get_json(form_reference["url"])
        form_generation = _form_generation(form, version_group_generations)
        if form_generation is None or form_generation > 3:
            continue

        slug = form["name"]
        if variety["is_default"] and slug == species["name"]:
            continue

        variant = form["form_name"]
        if not variant and slug.startswith(f"{species['name']}-"):
            variant = slug.removeprefix(f"{species['name']}-")

        yield {
            "slug": slug,
            "dex_number": dex_number,
            "species": species["name"],
            "variant": variant or None,
            "generation": form_generation,
        }


def make_json_catalog(destination: Path, max_dex_number: int = 386) -> None:
    """Write a Gen 3 Pokémon and trainer catalog from PokeAPI and game sources."""
    entries: list[dict[str, Any]] = []
    trainers = _trainers()
    seen_slugs: set[str] = set()

    progress_columns = (
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeRemainingColumn(),
    )
    with Progress(*progress_columns) as progress:
        loading_task = progress.add_task("Loading version groups", total=None)
        version_group_generations = _version_group_generations()
        progress.remove_task(loading_task)

        task = progress.add_task("Building catalog", total=max_dex_number)
        for current_species in _iter_species(max_dex_number):
            for variety in current_species["varieties"]:
                for entry in _catalog_entries(
                    current_species,
                    variety,
                    version_group_generations,
                ):
                    if entry["slug"] not in seen_slugs:
                        entries.append(entry)
                        seen_slugs.add(entry["slug"])
            progress.advance(task)

    entries.sort(key=lambda entry: (entry["dex_number"], entry["slug"]))
    catalog = {"pokemon": entries, "trainers": trainers}
    destination.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


@click.command(name="make-json-catalog")
@click.argument(
    "destination",
    type=click.Path(dir_okay=False, path_type=Path),
)
@click.option(
    "--max-dex-number",
    default=386,
    show_default=True,
    type=click.IntRange(min=1),
    help="Only include species up to this National Dex number.",
)
def command(destination: Path, max_dex_number: int) -> None:
    """Build a Gen 3 Pokémon and trainer JSON catalog."""
    try:
        make_json_catalog(destination, max_dex_number)
    except (OSError, ValueError, requests.RequestException) as error:
        raise click.ClickException(str(error)) from error
