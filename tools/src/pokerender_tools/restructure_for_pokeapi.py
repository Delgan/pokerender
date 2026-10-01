"""Adapt pokerender output to the PokeAPI sprites layout."""

import shutil
from pathlib import Path

import click

from pokerender._planning import supported_categories
from pokerender._registry import RendererVersion
from pokerender.assets import AssetFamily
from pokerender.catalog import Pokemon, by_slug, load_catalog

_GENERATION_NAMES = {1: "generation-i", 2: "generation-ii", 3: "generation-iii"}
_VERSION_NAMES = {
    (1, "red"): "red-blue",
    (1, "blue"): "red-blue",
    (1, "yellow"): "yellow",
    (2, "gold"): "gold",
    (2, "silver"): "silver",
    (2, "crystal"): "crystal",
    (3, "ruby-sapphire"): "ruby-sapphire",
    (3, "emerald"): "emerald",
    (3, "firered-leafgreen"): "firered-leafgreen",
}


def _pokemon_filename(pokemon: Pokemon, suffix: str) -> str:
    """Return the PokeAPI filename for a catalog entry."""
    form_ids = {
        ("castform", "sunny"): 10013,
        ("castform", "rainy"): 10014,
        ("castform", "snowy"): 10015,
        ("deoxys", "attack"): 10001,
        ("deoxys", "defense"): 10002,
        ("deoxys", "speed"): 10003,
    }
    form_id = form_ids.get((pokemon.species, pokemon.variant))
    if form_id is not None:
        return f"{form_id}{suffix}"

    name = str(pokemon.dex_number)
    if pokemon.species == "unown" and pokemon.variant is not None:
        variant = {
            "exclamation": "exclamation",
            "question": "question",
        }.get(pokemon.variant, pokemon.variant)
        name += f"-{variant}"
    return name + suffix


def _destination_path(
    relative: Path,
    catalog: list[Pokemon],
    destination: Path,
    *,
    with_transparency: bool = False,
) -> Path:
    """Return the PokeAPI path corresponding to one rendered sprite."""
    if len(relative.parts) != 5 or relative.parts[0][:3] != "gen":
        raise click.ClickException(f"unexpected pokerender path: {relative}")

    try:
        generation = int(relative.parts[0][3:])
    except ValueError as error:
        raise click.ClickException(f"unexpected pokerender path: {relative}") from error
    version = relative.parts[1]
    family = relative.parts[2]
    category = relative.parts[3]
    source_file = relative.parts[4]
    if family != AssetFamily.POKEMON:
        raise click.ClickException(f"unsupported asset family: {family}")
    slug = Path(source_file).stem
    pokemon = by_slug(catalog, slug)

    try:
        generation_name = _GENERATION_NAMES[generation]
        version_name = _VERSION_NAMES[generation, version]
        renderer_version = RendererVersion[version.upper().replace("-", "_")]
        valid_categories = supported_categories(renderer_version, AssetFamily.POKEMON)
    except (KeyError, ValueError) as error:
        raise click.ClickException(f"unsupported pokerender path: {relative}") from error
    if category not in valid_categories:
        raise click.ClickException(f"unsupported category: {category}")

    subdirectories = {
        "front-regular": (),
        "back-regular": ("back",),
        "front-shiny": ("shiny",),
        "back-shiny": ("back", "shiny"),
        "front-regular-animated": ("animated",),
        "front-shiny-animated": ("animated", "shiny"),
    }
    try:
        category_path = subdirectories[category]
    except KeyError as error:
        raise click.ClickException(f"unsupported category: {category}") from error

    if with_transparency and generation in (1, 2) and "animated" not in category_path:
        category_path = ("transparent", *category_path)

    return (
        destination
        / "pokemon"
        / "versions"
        / generation_name
        / version_name
        / Path(*category_path)
        / _pokemon_filename(pokemon, Path(source_file).suffix)
    )


def restructure_for_pokeapi(
    source: Path, destination: Path, *, with_transparency: bool = False
) -> None:
    """Copy a full pokerender output into the PokeAPI layout."""
    if not source.is_dir():
        raise click.ClickException(f"source is not a directory: {source}")

    catalog = load_catalog().pokemon
    source_files = [file for file in source.rglob("*") if file.is_file()]
    if not source_files:
        raise click.ClickException("input contains no rendered sprites")
    for source_file in source_files:
        relative = source_file.relative_to(source)
        target = _destination_path(
            relative,
            catalog,
            destination,
            with_transparency=with_transparency,
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_file, target)


@click.command(name="restructure-for-pokeapi")
@click.argument("source", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("destination", type=click.Path(file_okay=False, path_type=Path))
@click.option(
    "--with-transparency",
    is_flag=True,
    help="Put static generation I and II sprites in their transparent directory.",
)
def command(source: Path, destination: Path, with_transparency: bool) -> None:
    """Copy a full pokerender output into the PokeAPI sprites layout."""
    restructure_for_pokeapi(source, destination, with_transparency=with_transparency)
