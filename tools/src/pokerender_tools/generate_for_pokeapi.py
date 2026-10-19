"""Generate PokéRender sprites directly in the PokeAPI directory layout."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import click
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

from pokerender import RenderedSprite, Rgb555ConversionMethod, SpriteUnavailableError
from pokerender.assets import PokemonCategory, PokemonSprite
from pokerender.catalog import Pokemon, load_catalog
from pokerender.gen2.core import crystal, gold, silver
from pokerender.gen3.core import emerald, firered_leafgreen, ruby_sapphire

from .png_to_gif import png_to_gif

_GENERATION_NAMES = {2: "generation-ii", 3: "generation-iii"}
_VERSION_CONFIG = {
    "gold": (2, "gold", gold.render),
    "silver": (2, "silver", silver.render),
    "crystal": (2, "crystal", crystal.render),
    "ruby-sapphire": (3, "ruby-sapphire", ruby_sapphire.render),
    "emerald": (3, "emerald", emerald.render),
    "firered-leafgreen": (3, "firered-leafgreen", firered_leafgreen.render),
}
_CATEGORY_PATHS = {
    PokemonCategory.FRONT_REGULAR: (),
    PokemonCategory.BACK_REGULAR: ("back",),
    PokemonCategory.FRONT_SHINY: ("shiny",),
    PokemonCategory.BACK_SHINY: ("back", "shiny"),
}
_FORM_IDS = {
    ("castform", "sunny"): 10013,
    ("castform", "rainy"): 10014,
    ("castform", "snowy"): 10015,
    ("deoxys", "attack"): 10001,
    ("deoxys", "defense"): 10002,
    ("deoxys", "speed"): 10003,
}


@dataclass(frozen=True, slots=True)
class _RenderTask:
    renderer: Callable[..., RenderedSprite]
    sprite: PokemonSprite
    source: Path
    destination: Path
    generation: int
    animated: bool = False
    no_animation: bool | None = None
    no_added_transparency: bool = False


def _pokemon_filename(pokemon: Pokemon) -> str:
    """Return the PokeAPI filename for a catalog Pokémon entry."""
    form_id = _FORM_IDS.get((pokemon.species, pokemon.variant))
    if form_id is not None:
        return str(form_id)

    filename = str(pokemon.dex_number)
    if pokemon.species == "unown" and pokemon.variant is not None:
        filename += f"-{pokemon.variant}"
    return filename


def _destination(
    output: Path,
    generation: int,
    version: str,
    pokemon: Pokemon,
    category: PokemonCategory,
    *,
    transparent: bool = False,
    animated: bool = False,
) -> Path:
    subdirectories = _CATEGORY_PATHS[category]
    if animated:
        subdirectories = ("animated", *subdirectories)
    if transparent:
        subdirectories = ("transparent", *subdirectories)
    suffix = ".gif" if animated else ".png"
    return (
        output
        / "pokemon"
        / "versions"
        / _GENERATION_NAMES[generation]
        / version
        / Path(*subdirectories)
        / f"{_pokemon_filename(pokemon)}{suffix}"
    )


def _render_to_file(
    render: Callable[..., RenderedSprite],
    sprite: PokemonSprite,
    source: Path,
    destination: Path,
    *,
    generation: int,
    no_animation: bool | None = None,
    no_added_transparency: bool = False,
) -> bool:
    """Render one sprite, returning False when the renderer does not provide it."""
    options: dict[str, object] = {
        "rgb555_conversion_method": (
            Rgb555ConversionMethod.BIT_REPLICATION
            if generation == 2
            else Rgb555ConversionMethod.SCALE_TRUNCATE
        )
    }
    if generation == 2:
        options["no_added_transparency"] = no_added_transparency
        options["no_added_padding"] = no_added_transparency
    if no_animation is not None:
        options["no_animation"] = no_animation

    try:
        rendered = render(sprite, source, **options)
    except SpriteUnavailableError:
        return False

    destination.parent.mkdir(parents=True, exist_ok=True)
    rendered.save_to(destination)
    return True


def generate_for_pokeapi(
    destination: Path,
    *,
    pokegold: Path,
    pokecrystal: Path,
    pokeruby: Path,
    pokeemerald: Path,
    pokefirered: Path,
) -> None:
    """Generate supported generation II and III species sprites."""
    catalog = load_catalog().pokemon
    sources = {
        "gold": pokegold,
        "silver": pokegold,
        "crystal": pokecrystal,
        "ruby-sapphire": pokeruby,
        "emerald": pokeemerald,
        "firered-leafgreen": pokefirered,
    }
    categories = tuple(_CATEGORY_PATHS)
    tasks: list[_RenderTask] = []
    for version, (generation, version_name, render) in _VERSION_CONFIG.items():
        source = sources[version]
        pokemon_entries = (
            pokemon
            for pokemon in catalog
            if pokemon.generation <= generation
            and not pokemon.is_prototype
            # Deoxys-normal duplicates the base-form sprite in the PokéAPI layout.
            and not (pokemon.species == "deoxys" and pokemon.variant == "normal")
        )
        for pokemon in pokemon_entries:
            for category in categories:
                sprite = PokemonSprite(pokemon, category)
                if generation == 2:
                    for no_added_transparency in (False, True):
                        target = _destination(
                            destination,
                            generation,
                            version_name,
                            pokemon,
                            category,
                            transparent=not no_added_transparency,
                        )
                        tasks.append(
                            _RenderTask(
                                render,
                                sprite,
                                source,
                                target,
                                generation,
                                no_animation=True if version == "crystal" else None,
                                no_added_transparency=no_added_transparency,
                            )
                        )
                else:
                    target = _destination(destination, generation, version_name, pokemon, category)
                    tasks.append(_RenderTask(render, sprite, source, target, generation))

            if version == "crystal":
                for category in (PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY):
                    target = _destination(
                        destination,
                        generation,
                        version_name,
                        pokemon,
                        category,
                        animated=True,
                    ).with_suffix(".png")
                    tasks.append(
                        _RenderTask(
                            render,
                            PokemonSprite(pokemon, category),
                            source,
                            target,
                            generation,
                            animated=True,
                            no_animation=False,
                        )
                    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        TimeRemainingColumn(),
    ) as progress:
        for task in progress.track(tasks, description="Generating sprites"):
            rendered = _render_to_file(
                task.renderer,
                task.sprite,
                task.source,
                task.destination,
                generation=task.generation,
                no_animation=task.no_animation,
                no_added_transparency=task.no_added_transparency,
            )
            if task.animated and rendered:
                # Remove an old GIF because png_to_gif rejects existing destinations.
                task.destination.with_suffix(".gif").unlink(missing_ok=True)
                png_to_gif((task.destination,), yes=True)


@click.command(name="generate-for-pokeapi")
@click.argument("destination", type=click.Path(file_okay=False, path_type=Path))
@click.option(
    "--pokegold",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokegold checkout (also used for Silver sprites).",
)
@click.option(
    "--pokecrystal",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokecrystal checkout.",
)
@click.option(
    "--pokeruby",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokeruby checkout.",
)
@click.option(
    "--pokeemerald",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokeemerald checkout.",
)
@click.option(
    "--pokefirered",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokefirered checkout.",
)
def command(
    destination: Path,
    pokegold: Path,
    pokecrystal: Path,
    pokeruby: Path,
    pokeemerald: Path,
    pokefirered: Path,
) -> None:
    """Generate supported Gen II and III sprites in PokeAPI's layout."""
    generate_for_pokeapi(
        destination,
        pokegold=pokegold,
        pokecrystal=pokecrystal,
        pokeruby=pokeruby,
        pokeemerald=pokeemerald,
        pokefirered=pokefirered,
    )
