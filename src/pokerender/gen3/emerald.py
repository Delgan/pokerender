"""Generation 3 Emerald renderer."""

from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from .._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from ..assets import AssetFamily, PokemonCategory, SpriteRequest
from ._palette import read_jasc_palette


def families() -> tuple[AssetFamily, ...]:
    """Return the asset families supported by Emerald."""
    return (AssetFamily.POKEMON,)


def categories(family: AssetFamily) -> tuple[PokemonCategory, ...]:
    """Return the categories supported by Emerald for a family."""
    if family is AssetFamily.POKEMON:
        return tuple(PokemonCategory)
    return ()


def supports(request: SpriteRequest) -> bool:
    """Return whether Emerald contains the requested sprite."""
    return (
        request.asset.generation <= 3
        and request.category in categories(request.family)
        and request.asset.slug not in ("deoxys-defense", "deoxys-attack")
    )


@require_supported(supports)
def render(
    request: SpriteRequest,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Emerald sprite."""
    category = request.category
    pokemon = request.asset
    species = pokemon.species.replace("-", "_")
    src = pokeemerald / "graphics" / "pokemon" / species
    palette_src = src
    template_src = src

    if pokemon.species == "unown":
        variant = {
            "exclamation": "exclamation_mark",
            "question": "question_mark",
        }.get(pokemon.variant, pokemon.variant or "a")
        template_src /= variant
    elif pokemon.species == "castform":
        variant_src = src / (pokemon.variant or "normal")
        palette_src = variant_src
        template_src = variant_src

    palette_name, view = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    template_name = "anim_front" if view == "front" else "back"
    if pokemon.species == "deoxys" and pokemon.variant == "speed":
        crop_top = False
    else:
        crop_top = True

    colors = read_jasc_palette(palette_src / f"{palette_name}.pal")
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(template_src / f"{template_name}.png") as source:
        source.load()
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = files("pokerender").joinpath("data", "gen3-spinda-masks", "emerald.png")
            with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                source.paste(mask, mask=mask.convert("RGBA"))
        source.putpalette(palette)
        if source.height > 64:
            height = source.height // 2
            top = 0 if crop_top else height
            with source.crop((0, top, source.width, top + height)) as image:
                image.save(
                    output,
                    format="PNG",
                    bits=4,
                    pnginfo=sbit_555(),
                    compress_level=9,
                )
        else:
            source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
