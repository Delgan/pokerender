"""Shared rendering implementation for Generation 1 Red, Blue and Green."""

import re
from pathlib import Path

from PIL.ImagePalette import ImagePalette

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
from ..._palette import append_palette_color, read_rgb555_super_palette
from ..._rendering import RenderedSprite
from ..._resources import get_packaged_data
from ...assets import PokemonCategory, PokemonSprite, TrainerSprite


def render_pokemon(
    sprite: PokemonSprite,
    source: Path,
    *,
    mask_set: str,
    palette_nth: int,
    rgb555_conversion_method: Rgb555ConversionMethod,
    added_transparency: bool,
    added_padding: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    """Render one Red/Blue/Green Pokémon sprite."""
    pokemon = sprite.asset

    aliases = {"mr-mime": "mr.mime", "nidoran-f": "nidoranf", "nidoran-m": "nidoranm"}
    species_stem = aliases.get(pokemon.species, pokemon.species)

    is_back = sprite.category is PokemonCategory.BACK_REGULAR

    if is_back:
        source_path = source / "gfx" / "pokemon" / "back" / f"{species_stem}b.png"
    else:
        source_path = source / "gfx" / "pokemon" / "front" / f"{species_stem}.png"

    image = read_grayscale_image(source_path, bits=2)
    image = convert_grayscale_to_indexed(image, mapping=[3, 2, 1, 0])

    # Note that within each version pair, the two games actually have distinct SGB palettes.
    # However, Red and Blue monster palettes happen to match, thus there is no visible difference.
    # On the ohe other hand, Red and Green define a different white shade. We use Green by default.
    palette = _read_pokemon_palette(source, pokemon.species, rgb555_conversion_method, palette_nth)

    if added_transparency:
        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        gen1_masks = get_packaged_data() / "gen1-transparency-masks"
        mask_view = "back" if is_back else "front"
        mask_path = gen1_masks / mask_set / mask_view / f"{pokemon.slug}.png"
        mask = read_binary_image(mask_path)
        image = apply_transparency_mask(image, mask, transparency_index=4)

    if is_back:
        # See "scale_sprites.asm".
        image = resize_and_crop_image(image, size=(64, 64), box=(0, 0, 56, 56))
    elif added_padding:
        offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[image.width]
        background = 4 if added_transparency else 0
        image = pad_image(image, size=(56, 56), offset=offset, background=background)

    if gb_color_mode is not GbColorMode.DMG:
        image = recolorize_image(image, palette)
    elif not added_transparency:
        image = convert_indexed_to_grayscale(image, mapping=[3, 2, 1, 0])
    else:
        image = convert_indexed_to_grayscale_transparency(image, mapping=[3, 2, 1, 0])

    match gb_color_mode, added_transparency:
        case GbColorMode.DMG, False:
            png_bytes = encode_grayscale_l2(image, bits=2)
        case GbColorMode.DMG, True:
            png_bytes = encode_grayscale_l2(image, bits=4)
        case _, False:
            png_bytes = encode_indexed_rgb555(image, bits=2)
        case _, True:
            png_bytes = encode_indexed_rgb555(image, bits=4)

    return RenderedSprite(png_bytes)


def render_trainer(
    sprite: TrainerSprite,
    source: Path,
    *,
    mask_set: str,
    palette_nth: int,
    rgb555_conversion_method: Rgb555ConversionMethod,
    added_transparency: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    """Render one Red/Blue/Green trainer sprite."""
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
        "lt-surge": "lt.surge",
        "picnicker": "jr.trainerf",
        "professor-oak": "prof.oak",
        "psychic-m": "psychic",
        "rocket-grunt-m": "rocket",
        "super-nerd": "supernerd",
        "swimmer-m": "swimmer",
    }
    if sprite.asset.slug == "red":
        source_path = source / "gfx" / "player" / "red.png"
    else:
        sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug)
        source_path = source / "gfx" / "trainers" / f"{sprite_stem}.png"

    image = read_grayscale_image(source_path, bits=2)
    image = convert_grayscale_to_indexed(image, mapping=[3, 2, 1, 0])

    # Trainers use entry zero of MonsterPalettes in the battle palette lookup.
    palette_path = source / "data" / "sgb" / "sgb_palettes.asm"
    palette = read_rgb555_super_palette(
        palette_path, "PAL_MEWMON", rgb555_conversion_method, nth=palette_nth
    )

    if added_transparency:
        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        gen1_masks = get_packaged_data() / "gen1-transparency-masks"
        mask_path = gen1_masks / mask_set / "trainer" / f"{sprite.asset.slug}.png"
        mask = read_binary_image(mask_path)
        image = apply_transparency_mask(image, mask, transparency_index=4)

    if gb_color_mode is not GbColorMode.DMG:
        image = recolorize_image(image, palette)
    elif not added_transparency:
        image = convert_indexed_to_grayscale(image, mapping=[3, 2, 1, 0])
    else:
        image = convert_indexed_to_grayscale_transparency(image, mapping=[3, 2, 1, 0])

    match gb_color_mode, added_transparency:
        case GbColorMode.DMG, False:
            png_bytes = encode_grayscale_l2(image, bits=2)
        case GbColorMode.DMG, True:
            png_bytes = encode_grayscale_l2(image, bits=4)
        case _, False:
            png_bytes = encode_indexed_rgb555(image, bits=2)
        case _, True:
            png_bytes = encode_indexed_rgb555(image, bits=4)

    return RenderedSprite(png_bytes)


def _read_pokemon_palette(
    source: Path,
    species: str,
    rgb555_conversion_method: Rgb555ConversionMethod,
    palette_nth: int,
) -> ImagePalette:
    species_key = species.replace("-", "_").upper()
    palette_source = source / "data" / "pokemon" / "palettes.asm"
    pattern = rf"^\s*db\s+(PAL_[A-Z0-9_]+)\s*;\s*{re.escape(species_key)}\s*$"
    match = re.search(pattern, palette_source.read_text(), re.M)
    assert match
    group = match.group(1)
    palette_path = source / "data" / "sgb" / "sgb_palettes.asm"
    return read_rgb555_super_palette(palette_path, group, rgb555_conversion_method, nth=palette_nth)
