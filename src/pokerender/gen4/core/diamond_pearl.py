"""Generation 4 Diamond and Pearl renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_indexed_rgb555
from ..._image_ops import (
    apply_indexed_patch,
    recolorize_image,
    shift_image_down,
    split_hstacked_frames,
)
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
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite,
    pokediamond: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Diamond or Pearl Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokediamond: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    pokemon = sprite.asset
    graphics_root = pokediamond / "files" / "poketool" / "pokegra"
    graphics = graphics_root / "pokegra"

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

    is_front_sprite = PokemonCategory.is_front(sprite.category)
    is_shiny_sprite = PokemonCategory.is_shiny(sprite.category)

    if pokemon.species in otherpoke_form_orders:
        form_order = otherpoke_form_orders[pokemon.species]
        if pokemon.variant is None:
            source_form = form_order[0]
        else:
            source_form = form_aliases.get(pokemon.slug, pokemon.variant)
        form_index = form_order.index(source_form)

        # Member bases and strides follow sub_02068C00/sub_02068E88.
        otherpoke_member_layouts = {
            "arceus": (0x60, 1, 2, 0xAA, 2, 1),
            "burmy": (0x48, 1, 2, 0x92, 2, 1),
            "castform": (0x40, 4, 1, 0x8A, 1, 4),
            "cherrim": (0x5C, 2, 1, 0xA6, 1, 2),
            "deoxys": (0x00, 1, 2, 0x86, 0, 1),
            "gastrodon": (0x58, 2, 1, 0xA2, 2, 1),
            "shellos": (0x54, 2, 1, 0x9E, 2, 1),
            "unown": (0x08, 1, 2, 0x88, 0, 1),
            "wormadam": (0x4E, 1, 2, 0x98, 2, 1),
        }

        layout = otherpoke_member_layouts[pokemon.species]
        graphics_start, view_step, form_step, pal_start, pal_step, shiny_step = layout

        view_index = int(is_front_sprite)
        graphics_member = graphics_start + view_index * view_step + form_index * form_step
        palette_index = pal_start + form_index * pal_step + is_shiny_sprite * shiny_step

        otherpoke = graphics_root / "otherpoke"
        source_path = otherpoke / f"narc_{graphics_member:04}.NCGR"
        palette_path = otherpoke / f"narc_{palette_index:04}.NCLR"
        height_path = graphics_root / "height_o"
        height_member = graphics_start + form_index * form_step

        source = decode_ncgr_image(source_path)
        palette = decode_nclr_palette(palette_path, rgb555_conversion_method)
    else:
        assert pokemon.dex_number is not None
        source_path, gender_index = _regular_sprite_path(
            graphics, pokemon.dex_number, pokemon.variant, is_front_sprite
        )
        view_offset = 2 if is_front_sprite else 0
        palette_index = pokemon.dex_number * 6 + 4 + int(is_shiny_sprite)
        palette_path = graphics / f"narc_{palette_index:04}.pal"
        height_path = graphics_root / "height"
        height_member = pokemon.dex_number * 4 + view_offset + gender_index

        palette_source = read_jasc_palette(palette_path)
        palette = quantize_to_rgb555(palette_source, rgb555_conversion_method)
        source = read_indexed_image(source_path)

    if pokemon.species == "spinda" and is_front_sprite:
        patch_path = get_packaged_data() / "gen4-spinda-patches" / "all-versions.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    source = recolorize_image(source, palette)

    if PokemonCategory.is_back(sprite.category):
        (height_data,) = (height_path / f"narc_{height_member:04}.bin").read_bytes()
        source = shift_image_down(source, height_data, background=0)

    left, _ = split_hstacked_frames(source)
    png_bytes = encode_indexed_rgb555(left, bits=4)

    return RenderedSprite(png_bytes)


def _regular_sprite_path(
    graphics: Path, species: int, variant: str | None, is_front: bool
) -> tuple[Path, int]:
    """Return the gender-specific sprite and index, falling back for female-only species."""
    view_offset = 2 if is_front else 0
    female_path = graphics / f"narc_{species * 6 + view_offset:04}.png"
    if variant == "female":
        return female_path, 0

    male_path = graphics / f"narc_{species * 6 + view_offset + 1:04}.png"
    if male_path.is_file() and male_path.stat().st_size:
        return male_path, 1

    return female_path, 0
