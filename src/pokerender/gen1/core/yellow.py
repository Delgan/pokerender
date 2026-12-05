"""Generation 1 Yellow renderer."""

__all__ = ["get_support_spec", "render"]

import re
from pathlib import Path

from PIL.ImagePalette import ImagePalette

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod, rgb555_white_to_rgb888
from ..._image_decoding import read_binary_image, read_grayscale_image
from ..._image_encoding import encode_grayscale_l2, encode_indexed_rgb555
from ..._image_ops import (
    apply_transparency_mask,
    convert_grayscale_to_indexed,
    convert_indexed_to_grayscale,
    convert_indexed_to_grayscale_transparency,
    pad_image,
    recolorize_image,
    resize_and_crop_image,
)
from ..._palette import append_palette_color, read_rgb555_cgb_palette, read_rgb555_super_palette
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=1)
    trainer_set = TrainerSet(gen=1)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    *,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
) -> RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
    *,
    no_added_transparency: bool,
    no_added_padding: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    pokemon = sprite.asset

    aliases = {"mr-mime": "mr.mime", "nidoran-f": "nidoranf", "nidoran-m": "nidoranm"}
    species_stem = aliases.get(pokemon.species, pokemon.species)

    is_back = sprite.category is PokemonCategory.BACK_REGULAR

    if is_back:
        source_path = pokeyellow / "gfx" / "pokemon" / "back" / f"{species_stem}b.png"
    else:
        source_path = pokeyellow / "gfx" / "pokemon" / "front" / f"{species_stem}.png"

    source = read_grayscale_image(source_path, bits=2)
    source = convert_grayscale_to_indexed(source, mapping=[3, 2, 1, 0])
    palette_name = _resolve_pokemon_palette_name(pokeyellow, pokemon.species)
    palette = _read_palette(pokeyellow, palette_name, rgb555_conversion_method, gb_color_mode)

    if not no_added_transparency:
        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        gen1_masks = get_packaged_data() / "gen1-transparency-masks"
        mask_view = "back" if is_back else "front"
        mask_path = gen1_masks / "yellow" / mask_view / f"{pokemon.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if is_back:
        # See "scale_sprites.asm".
        source = resize_and_crop_image(source, size=(64, 64), box=(0, 0, 56, 56))
    elif not no_added_padding:
        offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
        background = 0 if no_added_transparency else 4
        source = pad_image(source, size=(56, 56), offset=offset, background=background)

    if gb_color_mode is not GbColorMode.DMG:
        source = recolorize_image(source, palette)
    elif no_added_transparency:
        source = convert_indexed_to_grayscale(source, mapping=[3, 2, 1, 0])
    else:
        source = convert_indexed_to_grayscale_transparency(source, mapping=[3, 2, 1, 0])

    match gb_color_mode, no_added_transparency:
        case GbColorMode.DMG, True:
            png_bytes = encode_grayscale_l2(source, bits=2)
        case GbColorMode.DMG, False:
            png_bytes = encode_grayscale_l2(source, bits=4)
        case _, True:
            png_bytes = encode_indexed_rgb555(source, bits=2)
        case _, False:
            png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
    *,
    no_added_transparency: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    aliases = {
        "bird-keeper": "birdkeeper",
        "blue": "rival1",
        "black-belt": "blackbelt",
        "blue-champion": "rival3",
        "blue-early": "rival1",
        "blue-late": "rival2",
        "bug-catcher": "bugcatcher",
        "camper": "jr.trainerm",
        "cool-trainer-f": "cooltrainerf",
        "cool-trainer-m": "cooltrainerm",
        "cue-ball": "cueball",
        "fisherman": "fisher",
        "jessie-and-james": "jessiejames",
        "lt-surge": "lt.surge",
        "picnicker": "jr.trainerf",
        "professor-oak": "prof.oak",
        "psychic-m": "psychic",
        "rocket-grunt-m": "rocket",
        "super-nerd": "supernerd",
        "swimmer-m": "swimmer",
    }
    if sprite.asset.slug == "red":
        source_path = pokeyellow / "gfx" / "player" / "red.png"
    else:
        sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug)
        source_path = pokeyellow / "gfx" / "trainers" / f"{sprite_stem}.png"

    source = read_grayscale_image(source_path, bits=2)
    source = convert_grayscale_to_indexed(source, mapping=[3, 2, 1, 0])
    # Trainers use entry zero of MonsterPalettes in the battle palette lookup.
    palette = _read_palette(pokeyellow, "PAL_MEWMON", rgb555_conversion_method, gb_color_mode)

    if not no_added_transparency:
        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        gen1_masks = get_packaged_data() / "gen1-transparency-masks"
        mask_path = gen1_masks / "yellow" / "trainer" / f"{sprite.asset.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if gb_color_mode is not GbColorMode.DMG:
        source = recolorize_image(source, palette)
    elif no_added_transparency:
        source = convert_indexed_to_grayscale(source, mapping=[3, 2, 1, 0])
    else:
        source = convert_indexed_to_grayscale_transparency(source, mapping=[3, 2, 1, 0])

    match gb_color_mode, no_added_transparency:
        case GbColorMode.DMG, True:
            png_bytes = encode_grayscale_l2(source, bits=2)
        case GbColorMode.DMG, False:
            png_bytes = encode_grayscale_l2(source, bits=4)
        case _, True:
            png_bytes = encode_indexed_rgb555(source, bits=2)
        case _, False:
            png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


def _resolve_pokemon_palette_name(pokeyellow: Path, species: str) -> str:
    species_key = species.replace("-", "_").upper()
    palette_source = pokeyellow / "data" / "pokemon" / "palettes.asm"
    pattern = rf"^\s*db\s+(PAL_[A-Z0-9_]+)\s*;\s*{re.escape(species_key)}\s*$"
    match = re.search(pattern, palette_source.read_text(), re.M)
    assert match
    (palette_name,) = match.groups("")
    return palette_name


def _read_palette(
    pokeyellow: Path,
    name: str,
    rgb555_conversion_method: Rgb555ConversionMethod,
    gb_color_mode: GbColorMode,
) -> ImagePalette:
    # To better understand palettes in Gen 1:
    #   - https://bulbapedia.bulbagarden.net/wiki/Color_palette_(Generations_I%E2%80%93II)
    #   - https://bulbapedia.bulbagarden.net/wiki/List_of_console-based_Pok%C3%A9mon_color_palettes_in_Generation_I
    #   - https://bulbapedia.bulbagarden.net/wiki/List_of_Pok%C3%A9mon_by_color_palette_in_Generation_I
    #   - https://bulbapedia.bulbagarden.net/wiki/List_of_color_palettes_by_index_number_in_Generation_I
    palette_path = pokeyellow / "data" / "sgb" / "sgb_palettes.asm"
    if gb_color_mode is GbColorMode.SGB:
        return read_rgb555_super_palette(palette_path, name, rgb555_conversion_method)
    return read_rgb555_cgb_palette(palette_path, name, rgb555_conversion_method)
