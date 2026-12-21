"""Generate PokéRender sprites directly in the PokeAPI directory layout."""

from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

import click
from PIL import Image
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

from pokerender import GbColorMode, RenderedSprite, Rgb555ConversionMethod, SpriteUnavailableError
from pokerender.assets import PokemonCategory, PokemonSprite
from pokerender.catalog import Pokemon, load_catalog
from pokerender.gen1.core import red_blue, red_green, yellow
from pokerender.gen2.core import crystal, gold, silver
from pokerender.gen3.core import emerald, firered_leafgreen, ruby_sapphire
from pokerender.gen4.core import diamond_pearl, heartgold_soulsilver, platinum

from .compare_images import low_bit_grayscale_transparency
from .png_to_gif import png_to_gif

_FRONT = PokemonCategory.FRONT_REGULAR
_BACK = PokemonCategory.BACK_REGULAR
_FRONT_SHINY = PokemonCategory.FRONT_SHINY
_BACK_SHINY = PokemonCategory.BACK_SHINY
_ICON = PokemonCategory.ICON

_OPAQUE = {"added_transparency": False, "added_padding": False}
_DMG = {"gb_color_mode": GbColorMode.DMG}
_SGB = {"gb_color_mode": GbColorMode.SGB}
_GBC = {"gb_color_mode": GbColorMode.GBC}
_STATIC = {"animated": False}
_ANIMATED = {"animated": True}
_REPLICATE = {"rgb555_conversion_method": Rgb555ConversionMethod.BIT_REPLICATION}
_TRUNCATE = {"rgb555_conversion_method": Rgb555ConversionMethod.SCALE_TRUNCATE}

_SPRITES = {
    # Generation I
    "generation-i/red-green-japan": (red_green, _FRONT, {}),
    "generation-i/red-green-japan/back": (red_green, _BACK, {}),
    "generation-i/red-green-japan/back/gray": (red_green, _BACK, _DMG),
    "generation-i/red-green-japan/gray": (red_green, _FRONT, _DMG),
    "generation-i/red-blue": (red_blue, _FRONT, _OPAQUE),
    "generation-i/red-blue/back": (red_blue, _BACK, _OPAQUE),
    "generation-i/red-blue/back/gray": (red_blue, _BACK, _OPAQUE | _DMG),
    "generation-i/red-blue/gray": (red_blue, _FRONT, _OPAQUE | _DMG),
    "generation-i/red-blue/transparent": (red_blue, _FRONT, {}),
    "generation-i/red-blue/transparent/back": (red_blue, _BACK, {}),
    "generation-i/red-blue/transparent/back/gray": (red_blue, _BACK, _DMG),
    "generation-i/red-blue/transparent/gray": (red_blue, _FRONT, _DMG),
    "generation-i/yellow": (yellow, _FRONT, _OPAQUE | _SGB),
    "generation-i/yellow/back": (yellow, _BACK, _OPAQUE | _SGB),
    "generation-i/yellow/back/gbc": (yellow, _BACK, _OPAQUE | _GBC),
    "generation-i/yellow/back/gray": (yellow, _BACK, _OPAQUE | _DMG),
    "generation-i/yellow/gbc": (yellow, _FRONT, _OPAQUE | _GBC),
    "generation-i/yellow/gray": (yellow, _FRONT, _OPAQUE | _DMG),
    "generation-i/yellow/transparent": (yellow, _FRONT, _GBC),
    "generation-i/yellow/transparent/back": (yellow, _BACK, _GBC),
    "generation-i/yellow/transparent/back/gray": (yellow, _BACK, _DMG),
    "generation-i/yellow/transparent/gray": (yellow, _FRONT, _DMG),
    # Generation II
    "generation-ii/gold": (gold, _FRONT, _OPAQUE | _REPLICATE),
    "generation-ii/gold/back": (gold, _BACK, _OPAQUE | _REPLICATE),
    "generation-ii/gold/back/shiny": (gold, _BACK_SHINY, _OPAQUE | _REPLICATE),
    "generation-ii/gold/shiny": (gold, _FRONT_SHINY, _OPAQUE | _REPLICATE),
    "generation-ii/gold/transparent": (gold, _FRONT, _REPLICATE),
    "generation-ii/gold/transparent/back": (gold, _BACK, _REPLICATE),
    "generation-ii/gold/transparent/back/shiny": (gold, _BACK_SHINY, _REPLICATE),
    "generation-ii/gold/transparent/shiny": (gold, _FRONT_SHINY, _REPLICATE),
    "generation-ii/silver": (silver, _FRONT, _OPAQUE | _REPLICATE),
    "generation-ii/silver/back": (silver, _BACK, _OPAQUE | _REPLICATE),
    "generation-ii/silver/back/shiny": (silver, _BACK_SHINY, _OPAQUE | _REPLICATE),
    "generation-ii/silver/shiny": (silver, _FRONT_SHINY, _OPAQUE | _REPLICATE),
    "generation-ii/silver/transparent": (silver, _FRONT, _REPLICATE),
    "generation-ii/silver/transparent/back": (silver, _BACK, _REPLICATE),
    "generation-ii/silver/transparent/back/shiny": (silver, _BACK_SHINY, _REPLICATE),
    "generation-ii/silver/transparent/shiny": (silver, _FRONT_SHINY, _REPLICATE),
    "generation-ii/crystal": (crystal, _FRONT, _OPAQUE | _STATIC | _REPLICATE),
    "generation-ii/crystal/back": (crystal, _BACK, _OPAQUE | _STATIC | _REPLICATE),
    "generation-ii/crystal/back/shiny": (crystal, _BACK_SHINY, _OPAQUE | _STATIC | _REPLICATE),
    "generation-ii/crystal/shiny": (crystal, _FRONT_SHINY, _OPAQUE | _STATIC | _REPLICATE),
    "generation-ii/crystal/transparent": (crystal, _FRONT, _STATIC | _REPLICATE),
    "generation-ii/crystal/transparent/back": (crystal, _BACK, _STATIC | _REPLICATE),
    "generation-ii/crystal/transparent/back/shiny": (crystal, _BACK_SHINY, _STATIC | _REPLICATE),
    "generation-ii/crystal/transparent/shiny": (crystal, _FRONT_SHINY, _STATIC | _REPLICATE),
    "generation-ii/crystal/animated": (crystal, _FRONT, _ANIMATED | _REPLICATE),
    "generation-ii/crystal/animated/shiny": (crystal, _FRONT_SHINY, _ANIMATED | _REPLICATE),
    # Generation III
    "generation-iii/emerald": (emerald, _FRONT, _TRUNCATE),
    "generation-iii/emerald/back": (emerald, _BACK, _TRUNCATE),
    "generation-iii/emerald/back/shiny": (emerald, _BACK_SHINY, _TRUNCATE),
    "generation-iii/emerald/shiny": (emerald, _FRONT_SHINY, _TRUNCATE),
    "generation-iii/firered-leafgreen": (firered_leafgreen, _FRONT, _TRUNCATE),
    "generation-iii/firered-leafgreen/back": (firered_leafgreen, _BACK, _TRUNCATE),
    "generation-iii/firered-leafgreen/back/shiny": (firered_leafgreen, _BACK_SHINY, _TRUNCATE),
    "generation-iii/firered-leafgreen/shiny": (firered_leafgreen, _FRONT_SHINY, _TRUNCATE),
    "generation-iii/icons": (emerald, _ICON, _STATIC | _TRUNCATE),
    "generation-iii/ruby-sapphire": (ruby_sapphire, _FRONT, _TRUNCATE),
    "generation-iii/ruby-sapphire/back": (ruby_sapphire, _BACK, _TRUNCATE),
    "generation-iii/ruby-sapphire/back/shiny": (ruby_sapphire, _BACK_SHINY, _TRUNCATE),
    "generation-iii/ruby-sapphire/shiny": (ruby_sapphire, _FRONT_SHINY, _TRUNCATE),
    # Generation IV
    "generation-iv/diamond-pearl": (diamond_pearl, _FRONT, _TRUNCATE),
    "generation-iv/diamond-pearl/back": (diamond_pearl, _BACK, _TRUNCATE),
    "generation-iv/diamond-pearl/back/shiny": (diamond_pearl, _BACK_SHINY, _TRUNCATE),
    "generation-iv/diamond-pearl/female": (diamond_pearl, _FRONT, _TRUNCATE),
    "generation-iv/diamond-pearl/shiny": (diamond_pearl, _FRONT_SHINY, _TRUNCATE),
    "generation-iv/diamond-pearl/shiny/female": (diamond_pearl, _FRONT_SHINY, _TRUNCATE),
    "generation-iv/platinum": (platinum, _FRONT, {}),
    "generation-iv/platinum/back": (platinum, _BACK, {}),
    "generation-iv/platinum/back/shiny": (platinum, _BACK_SHINY, {}),
    "generation-iv/platinum/female": (platinum, _FRONT, {}),
    "generation-iv/platinum/shiny": (platinum, _FRONT_SHINY, {}),
    "generation-iv/platinum/shiny/female": (platinum, _FRONT_SHINY, {}),
    "generation-iv/heartgold-soulsilver": (heartgold_soulsilver, _FRONT, _STATIC | _TRUNCATE),
    "generation-iv/heartgold-soulsilver/back": (heartgold_soulsilver, _BACK, _STATIC | _TRUNCATE),
    "generation-iv/heartgold-soulsilver/back/shiny": (
        heartgold_soulsilver,
        _BACK_SHINY,
        _STATIC | _TRUNCATE,
    ),
    "generation-iv/heartgold-soulsilver/female": (
        heartgold_soulsilver,
        _FRONT,
        _STATIC | _TRUNCATE,
    ),
    "generation-iv/heartgold-soulsilver/shiny": (
        heartgold_soulsilver,
        _FRONT_SHINY,
        _STATIC | _TRUNCATE,
    ),
    "generation-iv/heartgold-soulsilver/shiny/female": (
        heartgold_soulsilver,
        _FRONT_SHINY,
        _STATIC | _TRUNCATE,
    ),
}

_FORM_IDS = {
    ("castform", "sunny"): 10013,
    ("castform", "rainy"): 10014,
    ("castform", "snowy"): 10015,
    ("deoxys", "attack"): 10001,
    ("deoxys", "defense"): 10002,
    ("deoxys", "speed"): 10003,
    ("giratina", "origin"): 10007,
    ("rotom", "heat"): 10008,
    ("rotom", "wash"): 10009,
    ("rotom", "frost"): 10010,
    ("rotom", "fan"): 10011,
    ("rotom", "mow"): 10012,
    ("shaymin", "sky"): 10006,
    ("wormadam", "sandy"): 10004,
    ("wormadam", "trash"): 10005,
}

# Some Generation IV forms predate PokeAPI form IDs and are named "<dex>-<variant>".
_VARIANT_SUFFIX_SPECIES = {"arceus", "burmy", "cherrim", "gastrodon", "pichu", "shellos", "unown"}

# Variants duplicating the base form of their species, which is named by dex number alone.
_DEFAULT_VARIANTS = {
    "deoxys": "normal",
    "giratina": "altered",
    "mothim": "plant",
    "shaymin": "land",
    "wormadam": "plant",
}


@dataclass(frozen=True, slots=True)
class _RenderTask:
    renderer: Callable[..., RenderedSprite]
    sprite: PokemonSprite
    source: Path
    destination: Path
    options: dict[str, Any]
    as_gif: bool = False


def _pokemon_filename(pokemon: Pokemon) -> str:
    """Return the PokeAPI filename for a catalog Pokémon entry."""
    form_id = _FORM_IDS.get((pokemon.species, pokemon.variant))
    if form_id is not None:
        return str(form_id)

    filename = str(pokemon.dex_number)
    if pokemon.variant is not None and pokemon.species in _VARIANT_SUFFIX_SPECIES:
        filename += f"-{pokemon.variant}"
    return filename


def _destination(output: Path, path: Path, pokemon: Pokemon) -> Path:
    """Return the PokeAPI destination path of a rendered PNG."""
    return output / "pokemon" / "versions" / path / f"{_pokemon_filename(pokemon)}.png"


def _convert_transparent_grayscale(sprite: RenderedSprite) -> RenderedSprite:
    """Convert grayscale images with tRNS transparency to grayscale with alpha."""
    image = Image.open(BytesIO(sprite.data))
    if image.mode != "L" or "transparency" not in image.info:
        return sprite
    if getattr(image, "n_frames", 1) > 1:
        raise ValueError("animated grayscale PNGs are not supported")

    transparency = low_bit_grayscale_transparency(image)
    if transparency is not None:
        image.info["transparency"] = transparency
    la = image.convert("LA")

    output = BytesIO()
    la.save(output, format="PNG", compress_level=9)
    return RenderedSprite(output.getvalue())


def _render_to_file(task: _RenderTask) -> None:
    """Render one sprite and apply its PokeAPI-specific output transformations."""
    try:
        rendered = task.renderer(task.sprite, task.source, **task.options)
    except SpriteUnavailableError:
        return

    # Grayscale + tRNS may confuse some decoders: https://code.ffmpeg.org/FFmpeg/FFmpeg/issues/27091
    rendered = _convert_transparent_grayscale(rendered)

    task.destination.parent.mkdir(parents=True, exist_ok=True)
    rendered.save_to(task.destination)

    if task.as_gif:
        # Remove an old GIF because png_to_gif rejects existing destinations.
        task.destination.with_suffix(".gif").unlink(missing_ok=True)
        png_to_gif((task.destination,), yes=True)


def generate_for_pokeapi(
    destination: Path,
    *,
    pokered: Path,
    pokegreen: Path,
    pokeyellow: Path,
    pokegold: Path,
    pokecrystal: Path,
    pokeruby: Path,
    pokeemerald: Path,
    pokefirered: Path,
    pokediamond: Path,
    pokeplatinum: Path,
    pokeheartgold: Path,
) -> None:
    """Generate supported generation I, II, III and IV species sprites."""
    catalog = load_catalog().pokemon
    generations = {
        "generation-i": 1,
        "generation-ii": 2,
        "generation-iii": 3,
        "generation-iv": 4,
    }
    # Default variants duplicate the base form of their species, named by dex number alone.
    default_variants = {f"{species}-{variant}" for species, variant in _DEFAULT_VARIANTS.items()}
    pokemon_by_generation = {
        generation: tuple(
            pokemon
            for pokemon in catalog
            if generation in pokemon.generations and pokemon.slug not in default_variants
        )
        for generation in generations.values()
    }
    sources = {
        "red-green-japan": pokegreen,
        "red-blue": pokered,
        "yellow": pokeyellow,
        "gold": pokegold,
        "silver": pokegold,
        "crystal": pokecrystal,
        "ruby-sapphire": pokeruby,
        "emerald": pokeemerald,
        "firered-leafgreen": pokefirered,
        "diamond-pearl": pokediamond,
        "platinum": pokeplatinum,
        "heartgold-soulsilver": pokeheartgold,
        "icons": pokeemerald,
    }

    tasks: list[_RenderTask] = []
    for directory, (module, category, options) in _SPRITES.items():
        path = Path(directory)
        generation = generations[path.parts[0]]
        source = sources[path.parts[1]]
        is_female_directory = "female" in path.parts
        as_gif = "animated" in path.parts

        for pokemon in pokemon_by_generation[generation]:
            if (pokemon.variant == "female") != is_female_directory:
                continue

            renderer, repo = module, source

            if directory == "generation-iii/icons" and pokemon.slug in {
                "deoxys-attack",
                "deoxys-defense",
            }:
                renderer, repo = firered_leafgreen, pokefirered

            sprite = PokemonSprite(pokemon, category)
            dest = _destination(destination, path, pokemon)
            task = _RenderTask(renderer.render, sprite, repo, dest, options, as_gif=as_gif)
            tasks.append(task)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        TimeRemainingColumn(),
    ) as progress:
        for task in progress.track(tasks, description="Generating sprites"):
            _render_to_file(task)


@click.command(name="generate-for-pokeapi")
@click.argument("destination", type=click.Path(file_okay=False, path_type=Path))
@click.option(
    "--pokered",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokered checkout (also used for Blue sprites).",
)
@click.option(
    "--pokegreen",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokegreen checkout.",
)
@click.option(
    "--pokeyellow",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokeyellow checkout.",
)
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
@click.option(
    "--pokediamond",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokediamond checkout.",
)
@click.option(
    "--pokeplatinum",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokeplatinum checkout.",
)
@click.option(
    "--pokeheartgold",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Local pret/pokeheartgold checkout.",
)
def command(
    destination: Path,
    pokered: Path,
    pokegreen: Path,
    pokeyellow: Path,
    pokegold: Path,
    pokecrystal: Path,
    pokeruby: Path,
    pokeemerald: Path,
    pokefirered: Path,
    pokediamond: Path,
    pokeplatinum: Path,
    pokeheartgold: Path,
) -> None:
    """Generate supported Gen I, II, III and IV sprites in PokeAPI's layout."""
    generate_for_pokeapi(
        destination,
        pokered=pokered,
        pokegreen=pokegreen,
        pokeyellow=pokeyellow,
        pokegold=pokegold,
        pokecrystal=pokecrystal,
        pokeruby=pokeruby,
        pokeemerald=pokeemerald,
        pokefirered=pokefirered,
        pokediamond=pokediamond,
        pokeplatinum=pokeplatinum,
        pokeheartgold=pokeheartgold,
    )
