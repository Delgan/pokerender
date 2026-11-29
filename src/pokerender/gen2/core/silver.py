"""Generation 2 Silver renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod, rgb555_white_to_rgb888
from ..._image_decoding import read_binary_image, read_indexed_image
from ..._image_encoding import (
    encode_grayscale_l2,
    encode_indexed_rgb555,
)
from ..._image_ops import (
    apply_transparency_mask,
    convert_indexed_to_grayscale,
    convert_indexed_to_grayscale_transparency,
    pad_image,
    recolorize_image,
)
from ..._palette import (
    append_palette_color,
    get_image_palette,
    quantize_to_rgb555,
    read_rgb555_2color_palette,
)
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import PokemonCategory, PokemonSprite, TrainerCategory, TrainerSprite


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=2)
    trainer_set = TrainerSet(gen=2, exclude=("kris", "mysticalman"))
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
    pokegold: Path,
    *,
    japanese_variant: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
) -> RenderedSprite:
    """Render one Silver sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokegold: Path,
    *,
    japanese_variant: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    no_added_padding: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    pokemon = sprite.asset

    if pokemon.species == "unown":
        species_src = pokegold / "gfx" / "pokemon" / f"unown_{pokemon.variant or 'a'}"
        palette_src = pokegold / "gfx" / "pokemon" / "unown"
    else:
        aliases = {"farfetchd": "farfetch_d", "mr-mime": "mr__mime"}
        sprite_stem = aliases.get(pokemon.species, pokemon.species.replace("-", "_"))
        species_src = pokegold / "gfx" / "pokemon" / sprite_stem
        palette_src = species_src

    is_shiny = sprite.category in {PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY}
    is_back = sprite.category in {PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY}

    if is_back:
        source_path = species_src / "back.png"
    elif (species_src / "front.png").exists():
        source_path = species_src / "front.png"
    else:
        source_path = species_src / "front_silver.png"

    palette_path = palette_src / "shiny.pal"

    # See: https://tcrf.net/Pok%C3%A9mon_Gold_and_Silver/Version_Differences#Pok.C3.A9mon_Sprites
    japanese_masks_back = {
        "girafarig", "pichu", "pinsir", "politoed", "pupitar", "slugma", "sneasel", "sunkern",
    }  # fmt: skip

    japanese_masks_front = {
        "aipom", "donphan", "feraligatr", "jynx", "lanturn", "pichu", "slowpoke", "stantler",
        "teddiursa",
    }  # fmt: skip

    source = read_indexed_image(source_path, drop_transparency=True)

    if is_shiny:
        palette = read_rgb555_2color_palette(palette_path, rgb555_conversion_method)
    else:
        palette = quantize_to_rgb555(get_image_palette(source), rgb555_conversion_method)

    if not no_added_transparency:
        japanese_masks = japanese_masks_back if is_back else japanese_masks_front
        is_japanese_sprite = japanese_variant and pokemon.slug in japanese_masks
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_set = "silver-japanese" if is_japanese_sprite else "silver"
        mask_view = "back" if is_back else "front"
        mask_path = gen2_masks / mask_set / mask_view / f"{pokemon.slug}.png"

        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if not no_added_padding:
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
    pokegold: Path,
    *,
    japanese_variant: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    aliases = {
        "black-belt": "blackbelt_t",
        "ethan": "cal",
        "cool-trainer-f": "cooltrainer_f",
        "cool-trainer-m": "cooltrainer_m",
        "fisherman": "fisher",
        "lance": "champion",
        "professor-oak": "oak",
        "psychic-m": "psychic_t",
        "rocket-grunt-f": "grunt_f",
        "rocket-grunt-m": "grunt_m",
        "school-kid-m": "schoolboy",
        "silver": "rival1",
        "silver-early": "rival1",
        "silver-late": "rival2",
    }

    # See: https://tcrf.net/Pok%C3%A9mon_Gold_and_Silver/Version_Differences#Trainer_Sprites

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    trainer_dir = pokegold / "gfx" / "trainers"
    source_path = trainer_dir / f"{sprite_stem}.png"

    source = read_indexed_image(source_path, drop_transparency=True)

    palette = quantize_to_rgb555(get_image_palette(source), rgb555_conversion_method)

    if not no_added_transparency:
        japanese_masks = {"beauty", "fisherman", "medium", "sage", "swimmer-f"}
        is_japanese_sprite = japanese_variant and sprite.asset.slug in japanese_masks
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_set = "silver-japanese" if is_japanese_sprite else "silver"
        mask_path = gen2_masks / mask_set / "trainer" / f"{sprite.asset.slug}.png"

        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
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
