"""Generation 3 FireRed/LeafGreen renderer."""

__all__ = ["get_support_spec", "render"]

from importlib.resources import files as _files
from io import BytesIO as _BytesIO
from pathlib import Path as _Path

from PIL import Image as _Image
from PIL import ImagePalette as _ImagePalette

from .. import _dispatch, _rendering, _support
from .. import assets as _assets
from . import _palette


def get_support_spec() -> _support.SupportSpec[_assets.PokemonSprite | _assets.TrainerSprite]:
    """Return the renderer's sprite support specification."""
    return _support.SupportSpec(
        _support.PokemonSupport(
            filter=_support.CatalogFilter(max_gen=3, exclude=("deoxys-speed",)),
            categories=(
                _assets.PokemonCategory.FRONT_REGULAR,
                _assets.PokemonCategory.BACK_REGULAR,
                _assets.PokemonCategory.FRONT_SHINY,
                _assets.PokemonCategory.BACK_SHINY,
            ),
        ),
        _support.TrainerSupport(
            filter=_support.CatalogFilter(min_gen=3, max_gen=3, version="frlg"),
            categories=(_assets.TrainerCategory.FRONT,),
        ),
    )


@_dispatch.declare
@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.Sprite,
    pokefirered: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
) -> _rendering.RenderedSprite:
    """Render one FireRed/LeafGreen sprite."""
    raise NotImplementedError


@_dispatch.register(render)
def _(
    sprite: _assets.PokemonSprite,
    pokefirered: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
    category = sprite.category
    pokemon = sprite.asset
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

    colors = _palette.read_jasc_palette(palette_src / f"{palette_name}.pal")
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        _rendering.rgb555_to_rgb888(_rendering.rgb888_to_rgb555(color), rgb555_conversion_method)
        for color in colors
    )
    palette = _ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = _BytesIO()
    with _Image.open(template_src / f"{template_name}.png") as source:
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
                    pnginfo=_rendering.sbit_555(),
                    compress_level=9,
                )
        else:
            if pokemon.species == "spinda" and category.startswith("front-"):
                spots_pattern = _files("pokerender").joinpath(
                    "_data", "gen3-spinda-masks", "firered-leafgreen.png"
                )
                with spots_pattern.open("rb") as mask_file, _Image.open(mask_file) as mask:
                    source.paste(mask, mask=mask.convert("RGBA"))
            source.putpalette(palette)
            source.save(
                output, format="PNG", bits=4, pnginfo=_rendering.sbit_555(), compress_level=9
            )

    return _rendering.RenderedSprite(output.getvalue())


@_dispatch.register(render)
def _(
    sprite: _assets.TrainerSprite,
    pokefirered: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
    sprite_name = sprite.asset.slug.replace("-", "_")
    if sprite_name in {"brendan", "may"}:
        sprite_name = f"ruby_sapphire_{sprite_name}"
    source_path = (
        pokefirered / "graphics" / "trainers" / "front_pics" / f"{sprite_name}_front_pic.png"
    )
    palette_path = pokefirered / "graphics" / "trainers" / "palettes" / f"{sprite_name}.pal"
    colors = _palette.read_jasc_palette(palette_path)
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        _rendering.rgb555_to_rgb888(_rendering.rgb888_to_rgb555(color), rgb555_conversion_method)
        for color in colors
    )
    palette = _ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = _BytesIO()
    with _Image.open(source_path) as source:
        source.load()
        source.putpalette(palette)
        source.save(output, format="PNG", bits=4, pnginfo=_rendering.sbit_555(), compress_level=9)

    return _rendering.RenderedSprite(output.getvalue())
