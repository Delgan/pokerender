"""Generation 3 Ruby/Sapphire renderer."""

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
    return _support.SupportSpec(
        _support.PokemonSupport(
            filter=_support.CatalogFilter(
                max_gen=3, exclude=("deoxys-defense", "deoxys-attack", "deoxys-speed")
            ),
            categories=(
                _assets.PokemonCategory.FRONT_REGULAR,
                _assets.PokemonCategory.BACK_REGULAR,
                _assets.PokemonCategory.FRONT_SHINY,
                _assets.PokemonCategory.BACK_SHINY,
            ),
        ),
        _support.TrainerSupport(
            filter=_support.CatalogFilter(
                min_gen=3, max_gen=3, version="rse", exclude=excluded_trainers
            ),
            categories=(_assets.TrainerCategory.FRONT,),
        ),
    )


@_dispatch.declare
@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.Sprite,
    pokeruby: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
) -> _rendering.RenderedSprite:
    """Render one Ruby/Sapphire sprite."""
    raise NotImplementedError


@_dispatch.register(render)
def _(
    sprite: _assets.PokemonSprite,
    pokeruby: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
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

    colors = _palette.read_jasc_palette(src / f"{palette_name}.pal")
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
    with _Image.open(src / f"{template_name}.png") as image:
        image.load()
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = _files("pokerender").joinpath(
                "_data", "gen3-spinda-masks", "ruby-sapphire.png"
            )
            with spots_pattern.open("rb") as mask_file, _Image.open(mask_file) as mask:
                image.paste(mask, mask=mask.convert("RGBA"))
        image.putpalette(palette)
        image.save(output, format="PNG", bits=4, pnginfo=_rendering.sbit_555(), compress_level=9)

    return _rendering.RenderedSprite(output.getvalue())


@_dispatch.register(render)
def _(
    sprite: _assets.TrainerSprite,
    pokeruby: _Path,
    *,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
) -> _rendering.RenderedSprite:
    sprite_name = sprite.asset.slug.replace("-", "_")
    if sprite_name == "leader_wallace":
        sprite_name = "wallace"
    elif sprite_name == "champion_steven":
        sprite_name = "steven"
    source_path = pokeruby / "graphics" / "trainers" / f"{sprite_name}.png"

    output = _BytesIO()
    with _Image.open(source_path) as source:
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
