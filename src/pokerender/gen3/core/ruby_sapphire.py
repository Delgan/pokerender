"""Generation 3 Ruby/Sapphire renderer."""

__all__ = ["get_support_spec", "render"]

from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from ... import _dispatch as dispatch
from ..._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from ..._support import CatalogFilter, PokemonSupport, SupportSpec, TrainerSupport
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from .._palette import read_jasc_palette


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    # fmt: off
    excluded_trainers = (
        "aqua-leader-archie", "arena-tycoon-greta", "champion-wallace", "dome-ace-tucker",
        "elite-four-drake", "elite-four-glacia", "elite-four-phoebe", "elite-four-sidney",
        "factory-head-noland", "leader-brawly", "leader-flannery", "leader-juan",
        "leader-norman", "leader-roxanne", "leader-tate-and-liza", "leader-wattson",
        "leader-winona", "leaf", "magma-leader-maxie", "palace-maven-spenser",
        "pike-queen-lucy", "pyramid-king-brandon", "red", "salon-maiden-anabel",
    )
    # fmt: on
    return SupportSpec(
        PokemonSupport(
            filter=CatalogFilter(
                max_gen=3, exclude=("deoxys-defense", "deoxys-attack", "deoxys-speed")
            ),
            categories=(
                PokemonCategory.FRONT_REGULAR,
                PokemonCategory.BACK_REGULAR,
                PokemonCategory.FRONT_SHINY,
                PokemonCategory.BACK_SHINY,
            ),
        ),
        TrainerSupport(
            filter=CatalogFilter(min_gen=2, max_gen=3, version="rse", exclude=excluded_trainers),
            categories=(TrainerCategory.FRONT,),
        ),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: Sprite,
    pokeruby: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Ruby/Sapphire sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeruby: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    category = sprite.category
    pokemon = sprite.asset
    species = pokemon.species.replace("-", "_")
    src = pokeruby / "graphics" / "pokemon" / species

    palette_name, template_name = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    if pokemon.species == "unown":
        variant = {
            "exclamation": "exclamation_mark",
            "question": "question_mark",
        }.get(pokemon.variant, pokemon.variant or "a")
        template_name = f"{template_name}_{variant}"
    elif pokemon.species == "castform":
        variant = pokemon.variant or "normal"
        template_name = f"{template_name}_{variant}_form"
        palette_suffix = "_shiny" if category.endswith("-shiny") else ""
        palette_name = f"{variant}_form{palette_suffix}"

    colors = read_jasc_palette(src / f"{palette_name}.pal")
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(src / f"{template_name}.png") as image:
        image.load()
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = files("pokerender").joinpath(
                "_data", "gen3-spinda-masks", "ruby-sapphire.png"
            )
            with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                image.paste(mask, mask=mask.convert("RGBA"))
        image.putpalette(palette)
        image.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeruby: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    sprite_name = sprite.asset.slug.replace("-", "_")
    if sprite_name == "leader_wallace":
        sprite_name = "wallace"
    elif sprite_name == "champion_steven":
        sprite_name = "steven"
    source_path = pokeruby / "graphics" / "trainers" / f"{sprite_name}.png"

    output = BytesIO()
    with Image.open(source_path) as source:
        source.load()
        source_palette = source.getpalette()
        if source_palette is None or len(source_palette) < 48:
            raise ValueError(f"trainer sprite has no 16-color palette: {source_path}")
        colors = tuple(
            (
                source_palette[index],
                source_palette[index + 1],
                source_palette[index + 2],
            )
            for index in range(0, 48, 3)
        )
        colors = tuple(
            rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
        )
        source.putpalette(
            ImagePalette.ImagePalette(
                "RGB", bytes(component for color in colors for component in color)
            )
        )
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
