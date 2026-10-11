"""Generation 3 Emerald renderer."""

__all__ = ["get_support_spec", "render"]

from importlib.resources import files as _files
from io import BytesIO as _BytesIO
from pathlib import Path as _Path

from PIL import Image as _Image
from PIL import ImagePalette as _ImagePalette

from .. import _dispatch, _rendering, _support
from .. import assets as _assets
from . import _palette


@_support.support_spec_from_matcher((_assets.PokemonSprite, _assets.TrainerSprite))
def get_support_spec(category: _assets.SpriteCategory) -> _support.Support | None:
    """Return the support constraints for a category, or None if unsupported."""
    match category:
        case (
            _assets.PokemonCategory.FRONT_REGULAR
            | _assets.PokemonCategory.BACK_REGULAR
            | _assets.PokemonCategory.FRONT_SHINY
            | _assets.PokemonCategory.BACK_SHINY
        ):
            return _support.Support(max_gen=3, exclude=("deoxys-defense", "deoxys-attack"))
        case _assets.TrainerCategory.FRONT:
            return _support.Support(
                min_gen=3,
                max_gen=3,
                version="rse",
                exclude=("magma-admin-f", "leader-wallace"),
            )
        case _:
            return None


@_dispatch.declare
@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.Sprite,
    pokeemerald: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
) -> _rendering.RenderedSprite:
    """Render one Emerald sprite."""
    raise NotImplementedError


@_dispatch.register(render)
def _(
    sprite: _assets.PokemonSprite,
    pokeemerald: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
    category = sprite.category
    pokemon = sprite.asset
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
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = _files("pokerender").joinpath(
                "_data", "gen3-spinda-masks", "emerald.png"
            )
            with spots_pattern.open("rb") as mask_file, _Image.open(mask_file) as mask:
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
                    pnginfo=_rendering.sbit_555(),
                    compress_level=9,
                )
        else:
            source.save(
                output, format="PNG", bits=4, pnginfo=_rendering.sbit_555(), compress_level=9
            )

    return _rendering.RenderedSprite(output.getvalue())


@_dispatch.register(render)
def _(
    sprite: _assets.TrainerSprite,
    pokeemerald: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
    sprite_name = sprite.asset.slug.replace("cool-trainer-", "cooltrainer-").replace("-", "_")
    if sprite_name == "magma_admin_m":
        sprite_name = "magma_admin"
    elif sprite_name == "champion_steven":
        sprite_name = "steven"
    source_path = pokeemerald / "graphics" / "trainers" / "front_pics" / f"{sprite_name}.png"
    palette_path = pokeemerald / "graphics" / "trainers" / "palettes" / f"{sprite_name}.pal"

    output = _BytesIO()
    with _Image.open(source_path) as source:
        source.load()
        if palette_path.is_file():
            colors = _palette.read_jasc_palette(palette_path)
        else:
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

        if len(colors) != 16:
            raise ValueError(f"expected 16 palette entries, got {len(colors)}")
        colors = tuple(
            _rendering.rgb555_to_rgb888(
                _rendering.rgb888_to_rgb555(color), rgb555_conversion_method
            )
            for color in colors
        )
        source.putpalette(
            _ImagePalette.ImagePalette(
                "RGB", bytes(component for color in colors for component in color)
            )
        )
        source.save(output, format="PNG", bits=4, pnginfo=_rendering.sbit_555(), compress_level=9)

    return _rendering.RenderedSprite(output.getvalue())
