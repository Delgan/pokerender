"""Generation 4 Diamond and Pearl renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_indexed_rgb555
from ..._image_ops import apply_indexed_patch, recolorize_image, split_hstacked_frames
from ..._palette import quantize_to_rgb555, read_jasc_palette
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec
from ...assets import PokemonCategory, PokemonSprite
from ._nitro_graphics import decode_ncgr_image, decode_nclr_palette


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(
        gen=4,
        exclude=(
            "pichu-spiky-eared",
            "rotom-heat",
            "rotom-wash",
            "rotom-frost",
            "rotom-fan",
            "rotom-mow",
            "giratina-origin",
            "shaymin-sky",
        ),
    )
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite,
    pokediamond: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Diamond or Pearl regular front Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokediamond: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    pokemon = sprite.asset
    graphics = pokediamond / "files" / "poketool" / "pokegra" / "pokegra"

    # These orders match Diamond/Pearl's MON_DATA_FORM values.
    otherpoke_form_orders = {
        "arceus": (
            "normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel",
            "mystery", "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark",
        ),
        "burmy": ("plant", "sandy", "trash"),
        "castform": ("normal", "sun", "rain", "ice"),
        "cherrim": ("normal", "sunshine"),
        "deoxys": ("normal", "attack", "defense", "speed"),
        "gastrodon": ("west", "east"),
        "shellos": ("west", "east"),
        "unown": (
            "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
            "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
            "exclamation_mark", "question_mark",
        ),
        "wormadam": ("plant", "sandy", "trash"),
    }  # fmt: skip

    form_aliases = {
        "arceus-unknown": "mystery",
        "castform-sunny": "sun",
        "castform-rainy": "rain",
        "castform-snowy": "ice",
        "cherrim-overcast": "normal",
        "unown-exclamation": "exclamation_mark",
        "unown-question": "question_mark",
    }

    if pokemon.species in otherpoke_form_orders:
        form_order = otherpoke_form_orders[pokemon.species]
        if pokemon.variant is None:
            source_form = form_order[0]
        else:
            source_form = form_aliases.get(pokemon.slug, pokemon.variant)
        form_index = form_order.index(source_form)

        # Member bases and strides follow sub_02068C00 for front sprites (sp10=2).
        otherpoke_member_layouts = {
            "arceus": (0x61, 2, 0xAA, 2, 1),
            "burmy": (0x49, 2, 0x92, 2, 1),
            "castform": (0x44, 1, 0x8A, 1, 4),
            "cherrim": (0x5E, 1, 0xA6, 1, 2),
            "deoxys": (0x01, 2, 0x86, 0, 1),
            "gastrodon": (0x5A, 1, 0xA2, 2, 1),
            "shellos": (0x56, 1, 0x9E, 2, 1),
            "unown": (0x09, 2, 0x88, 0, 1),
            "wormadam": (0x4F, 2, 0x98, 2, 1),
        }

        layout = otherpoke_member_layouts[pokemon.species]
        src_start, src_step, pal_start, pal_step, shiny_step = layout

        otherpoke = pokediamond / "files" / "poketool" / "pokegra" / "otherpoke"
        source_path = otherpoke / f"narc_{src_start + form_index * src_step:04}.NCGR"
        palette_index = pal_start + form_index * pal_step + sprite.category.is_shiny() * shiny_step
        palette_path = otherpoke / f"narc_{palette_index:04}.NCLR"

        source = decode_ncgr_image(source_path)
        palette = decode_nclr_palette(palette_path, rgb555_conversion_method)
    else:
        assert pokemon.dex_number is not None
        source_path = _regular_sprite_path(graphics, pokemon.dex_number, pokemon.variant)
        palette_index = pokemon.dex_number * 6 + 4 + sprite.category.is_shiny()
        palette_path = graphics / f"narc_{palette_index:04}.pal"

        palette_source = read_jasc_palette(palette_path)
        palette = quantize_to_rgb555(palette_source, rgb555_conversion_method)
        source = read_indexed_image(source_path)

    if pokemon.species == "spinda" and sprite.category.is_front():
        patch_path = get_packaged_data() / "gen4-spinda-patches" / "heartgold-soulsilver.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    source = recolorize_image(source, palette)

    left, _ = split_hstacked_frames(source)
    png_bytes = encode_indexed_rgb555(left, bits=4)

    return RenderedSprite(png_bytes)


def _regular_sprite_path(graphics: Path, species: int, variant: str | None) -> Path:
    """Return the gender-specific front image, falling back for female-only species."""
    female_path = graphics / f"narc_{species * 6 + 2:04}.png"
    if variant == "female":
        return female_path

    male_path = graphics / f"narc_{species * 6 + 3:04}.png"
    if male_path.is_file() and male_path.stat().st_size:
        return male_path

    return female_path
