"""Renderer for the 1999 Silver Spaceworld demo."""

__all__ = ["get_support_spec", "render"]

from io import BytesIO
from pathlib import Path

from PIL import Image

from ... import _dispatch as dispatch
from ..._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    sbit_555,
)
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from ._rom_decoding import get_species, get_trainers, read_pokemon_sprite, read_trainer_sprite


def _trainer_source_names() -> dict[str, str]:
    """Return trainer filename overrides for names that differ from their slugs."""
    return {
        "ethan": "cal",
        "fisherman": "fisher",
        "professor-oak": "oak",
        "school-kid-m": "schoolboy",
        "black-belt": "blackbelt_t",
        "cool-trainer-f": "cooltrainer_f",
        "cool-trainer-m": "cooltrainer_m",
        "lance": "champion",
        "psychic-m": "psychic_t",
        "rocket-grunt-f": "grunt_f",
        "rocket-grunt-m": "grunt_m",
        "agatha": "koga",
        "blaine-placeholder": "executive_f",
        "engineer": "rival2",
        "giovanni": "will",
        "kurt": "scientist",
        "lorelei": "karen",
        "silver": "rival1",
        "soldier": "boarder",
        "sportsman": "executive_m",
        "teacher-m": "skier",
    }


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=2)
    trainer_set = TrainerSet(
        gen=2,
        exclude=(
            "boarder",
            "will",
            "karen",
            "koga",
            "scientist",
            "skier",
            "silver-early",
            "silver-late",
            "executive-f",
            "executive-m",
            "kris",
            "mysticalman",
        ),
        include=(
            "agatha",
            "blaine-placeholder",
            "engineer",
            "giovanni",
            "kurt",
            "lorelei",
            "soldier",
            "sportsman",
            "teacher-m",
        ),
    )
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


def _sprite_pixels(tiles: bytes, width_tiles: int, height_tiles: int) -> bytes:
    """Convert the ROM's vertically stored 2bpp tiles to row-major pixels."""
    width, height = width_tiles * 8, height_tiles * 8
    pixels = bytearray(width * height)
    for y in range(height):
        for x in range(width):
            tile = (x // 8) * height_tiles + (y // 8)
            low, high = tiles[tile * 16 + (y & 7) * 2 : tile * 16 + (y & 7) * 2 + 2]
            bit = 7 - (x & 7)
            pixels[y * width + x] = ((low >> bit) & 1) | (((high >> bit) & 1) << 1)
    return bytes(pixels)


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: Sprite,
    pokesilver_spaceworld: Path,
    silver_sw99_gbc: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one Silver Spaceworld '99 sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokesilver_spaceworld: Path,
    silver_sw99_gbc: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one decoded Pokémon sprite with its regular or shiny palette."""
    is_back = sprite.category in (
        PokemonCategory.BACK_REGULAR,
        PokemonCategory.BACK_SHINY,
    )
    shiny = sprite.category in (PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY)
    tiles, width_tiles, height_tiles, palette = read_pokemon_sprite(
        silver_sw99_gbc.read_bytes(),
        get_species(pokesilver_spaceworld),
        sprite.asset.species,
        sprite.asset.variant,
        is_back=is_back,
        shiny=shiny,
        no_fixed_palette=no_fixed_palette,
    )
    size = (width_tiles * 8, height_tiles * 8)
    mode = "P" if sgb_color else "L"
    image = Image.frombytes(mode, size, _sprite_pixels(tiles, width_tiles, height_tiles))
    rgb_palette = (
        bytes(
            channel
            for color in palette
            for channel in rgb555_to_rgb888(color, rgb555_conversion_method)
        )
        if sgb_color
        else None
    )

    if rgb_palette is not None:
        image.putpalette(rgb_palette)
    else:
        image = image.point([255, 170, 85, 0] + [0] * 252)

    if not no_added_padding:
        if is_back:
            offset = (8, 8)
        else:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(image.width)
            if offset is None or image.width != image.height:
                raise ValueError(f"unsupported front sprite dimensions: {image.size}")
        canvas = Image.new(mode, (56, 56), 0 if sgb_color else 255)
        if rgb_palette is not None:
            canvas.putpalette(rgb_palette)
        canvas.paste(image, offset)
        image = canvas

    output = BytesIO()
    if sgb_color:
        image.save(
            output,
            format="PNG",
            pnginfo=sbit_555(),
            bits=2,
            compress_level=9,
        )
    else:
        image.save(output, format="PNG", bits=2, compress_level=9)
    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokesilver_spaceworld: Path,
    silver_sw99_gbc: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_padding: bool = False,
) -> RenderedSprite:
    """Render one 56x56 Silver Spaceworld trainer portrait."""
    trainer_name = _trainer_source_names().get(
        sprite.asset.slug, sprite.asset.slug.replace("-", "_")
    )
    tiles, palette = read_trainer_sprite(
        silver_sw99_gbc.read_bytes(),
        get_trainers(pokesilver_spaceworld),
        trainer_name,
    )
    mode = "P" if sgb_color else "L"
    image = Image.frombytes(mode, (56, 56), _sprite_pixels(tiles, 7, 7))
    if sgb_color:
        image.putpalette(
            bytes(
                channel
                for color in palette
                for channel in rgb555_to_rgb888(color, rgb555_conversion_method)
            )
        )
    else:
        image = image.point([255, 170, 85, 0] + [0] * 252)

    output = BytesIO()
    if sgb_color:
        image.save(
            output,
            format="PNG",
            pnginfo=sbit_555(),
            bits=2,
            compress_level=9,
        )
    else:
        image.save(output, format="PNG", bits=2, compress_level=9)
    return RenderedSprite(output.getvalue())
