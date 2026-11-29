"""Renderer for the 1999 Gold Spaceworld demo."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod, rgb555_to_rgb888, rgb555_white_to_rgb888
from ..._image_decoding import read_binary_image
from ..._image_encoding import encode_grayscale_l2, encode_indexed_rgb555
from ..._image_ops import (
    apply_transparency_mask,
    convert_indexed_to_grayscale,
    convert_indexed_to_grayscale_transparency,
    pad_image,
    recolorize_image,
)
from ..._palette import (
    append_palette_color,
    decode_rgb555_2color_palette,
    get_palette_color,
    replace_palette_color,
)
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)
from ._rom_decoding import (
    decode_sprite_image,
    extract_pokemon_palette,
    extract_species_sprite,
    extract_trainer_palette,
    extract_trainer_sprite,
    extract_unown_sprite,
    get_species_index,
    get_trainer_index,
)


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
            "teacher",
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
            "teacher-f",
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


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokesilver_spaceworld: Path,
    gold_sw99_gbc: Path,
    *,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one Gold Spaceworld '99 sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokesilver_spaceworld: Path,
    gold_sw99_gbc: Path,
    *,
    gb_color_mode: GbColorMode,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    no_added_padding: bool,
    no_fixed_palette: bool,
) -> RenderedSprite:
    species = sprite.asset.species
    aliases = {
        "farfetchd": "farfetch_d",
        "mr-mime": "mr__mime",
    }
    sprite_stem = aliases.get(species, species.replace("-", "_"))

    is_back = sprite.category in {PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY}
    is_shiny = sprite.category in {PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY}

    rom = gold_sw99_gbc.read_bytes()
    species_index = get_species_index(pokesilver_spaceworld, sprite_stem)

    if species == "unown":
        letter = sprite.asset.variant or "a"
        tiles, width, height = extract_unown_sprite(rom, species_index, letter, is_back=is_back)
    else:
        tiles, width, height = extract_species_sprite(rom, species_index, is_back=is_back)

    source = decode_sprite_image(tiles, width, height)

    if not no_added_transparency:
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_view = "back" if is_back else "front"
        mask_path = gen2_masks / "gold-sw99" / mask_view / f"{sprite.asset.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if not no_added_padding:
        offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
        background = 0 if no_added_transparency else 4
        source = pad_image(source, size=(56, 56), offset=offset, background=background)

    if gb_color_mode is not GbColorMode.DMG:
        palette_data = extract_pokemon_palette(rom, species_index, shiny=is_shiny)
        palette = decode_rgb555_2color_palette(palette_data, rgb555_conversion_method)

        if species == "chansey" and is_shiny and not no_fixed_palette:
            # This RGB555 mock-up color is suggested by TCRF.net.
            darker_pink = get_palette_color(palette, color_index=1)
            fixed_pink = rgb555_to_rgb888((27, 19, 23), rgb555_conversion_method)
            palette = replace_palette_color(palette, color_index=1, color=fixed_pink)
            palette = replace_palette_color(palette, color_index=2, color=darker_pink)

        if not no_added_transparency:
            white = rgb555_white_to_rgb888(rgb555_conversion_method)
            palette = append_palette_color(palette, white)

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
    pokesilver_spaceworld: Path,
    gold_sw99_gbc: Path,
    *,
    gb_color_mode: GbColorMode,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
) -> RenderedSprite:
    # See https://tcrf.net/Proto:Pok%C3%A9mon_Gold_and_Silver/Spaceworld_1999_Demo/Graphic_Differences#Trainer_Sprites
    aliases = {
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
        "teacher-f": "teacher",
        "teacher-m": "skier",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    trainer_index = get_trainer_index(pokesilver_spaceworld, sprite_stem, "gold")

    rom = gold_sw99_gbc.read_bytes()
    tiles = extract_trainer_sprite(rom, trainer_index)
    source = decode_sprite_image(tiles, 7, 7)

    if not no_added_transparency:
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_path = gen2_masks / "gold-sw99" / "trainer" / f"{sprite.asset.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if gb_color_mode is not GbColorMode.DMG:
        palette_data = extract_trainer_palette(rom, trainer_index)
        palette = decode_rgb555_2color_palette(palette_data, rgb555_conversion_method)
        if not no_added_transparency:
            white = rgb555_white_to_rgb888(rgb555_conversion_method)
            palette = append_palette_color(palette, white)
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
