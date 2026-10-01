"""Generation 3 Ruby/Sapphire renderer."""

from importlib.resources import files
from io import BytesIO
from pathlib import Path
from typing import cast

from PIL import Image, ImagePalette

from .._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from ..assets import AssetFamily, PokemonCategory, PokemonRequest, SpriteRequest
from ._palette import read_jasc_palette


def families() -> tuple[AssetFamily, ...]:
    """Return the asset families supported by Ruby/Sapphire."""
    return (AssetFamily.POKEMON,)


def categories(family: AssetFamily) -> tuple[PokemonCategory, ...]:
    """Return the categories supported by Ruby/Sapphire for a family."""
    if family is AssetFamily.POKEMON:
        return tuple(PokemonCategory)
    return ()


def supports(request: SpriteRequest) -> bool:
    """Return whether Ruby/Sapphire contains the requested sprite."""
    return (
        request.asset.generation <= 3
        and request.category in categories(request.family)
        and request.asset.slug not in ("deoxys-defense", "deoxys-attack", "deoxys-speed")
    )


@require_supported(supports)
def render(
    request: SpriteRequest,
    pokeruby: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Ruby/Sapphire sprite."""
    request = cast(PokemonRequest, request)
    category = request.category
    pokemon = request.asset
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
                "data", "gen3-spinda-masks", "ruby-sapphire.png"
            )
            with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                image.paste(mask, mask=mask.convert("RGBA"))
        image.putpalette(palette)
        image.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
