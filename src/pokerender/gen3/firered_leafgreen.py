"""Generation 3 FireRed/LeafGreen renderer."""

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
from .._support import Support, support_spec_from_matcher
from ..assets import (
    AssetCategory,
    AssetFamily,
    PokemonCategory,
    SpriteRequest,
    TrainerCategory,
    TrainerRequest,
)
from ._palette import read_jasc_palette


@support_spec_from_matcher
def get_support_spec(family: AssetFamily, category: AssetCategory) -> Support | None:
    """Return the support constraints for a family/category, or None if unsupported."""
    match family, category:
        case AssetFamily.POKEMON, (
            PokemonCategory.FRONT_REGULAR
            | PokemonCategory.BACK_REGULAR
            | PokemonCategory.FRONT_SHINY
            | PokemonCategory.BACK_SHINY
        ):
            return Support(max_gen=3, exclude=("deoxys-speed",))
        case AssetFamily.TRAINER, TrainerCategory.FRONT:
            return Support(min_gen=3, max_gen=3, version="frlg")
        case _:
            return None


def _render_trainer(
    request: TrainerRequest,
    pokefirered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    sprite_name = request.asset.slug.replace("-", "_")
    if sprite_name in {"brendan", "may"}:
        sprite_name = f"ruby_sapphire_{sprite_name}"
    source_path = (
        pokefirered / "graphics" / "trainers" / "front_pics" / f"{sprite_name}_front_pic.png"
    )
    palette_path = pokefirered / "graphics" / "trainers" / "palettes" / f"{sprite_name}.pal"
    colors = read_jasc_palette(palette_path)
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(source_path) as source:
        source.load()
        source.putpalette(palette)
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@require_supported(get_support_spec)
def render(
    request: SpriteRequest,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one FireRed/LeafGreen sprite."""
    if isinstance(request, TrainerRequest):
        return _render_trainer(request, pokefirered, rgb555_conversion_method)

    category = request.category
    pokemon = request.asset
    species = pokemon.species.replace("-", "_")
    src = pokefirered / "graphics" / "pokemon" / species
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

    palette_name, template_name = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    deoxys_crop_top = True
    if pokemon.species == "deoxys":
        if pokemon.slug == "deoxys-defense":
            template_name += "_def"
            deoxys_crop_top = False
        elif pokemon.slug == "deoxys-attack":
            deoxys_crop_top = False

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
        if pokemon.species == "deoxys":
            height = source.height // 2
            top = 0 if deoxys_crop_top else height
            with source.crop((0, top, source.width, top + height)) as image:
                image.putpalette(palette)
                image.save(
                    output,
                    format="PNG",
                    bits=4,
                    pnginfo=sbit_555(),
                    compress_level=9,
                )
        else:
            if pokemon.species == "spinda" and category.startswith("front-"):
                spots_pattern = files("pokerender").joinpath(
                    "_data", "gen3-spinda-masks", "firered-leafgreen.png"
                )
                with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                    source.paste(mask, mask=mask.convert("RGBA"))
            source.putpalette(palette)
            source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
