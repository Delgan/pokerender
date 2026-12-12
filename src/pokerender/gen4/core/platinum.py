"""Generation 4 Platinum renderer."""

__all__ = ["get_support_spec", "render"]

import json
from pathlib import Path

from ndspy.narc import NARC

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


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=4, exclude=("pichu-spiky-eared",))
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
    pokeplatinum: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Platinum Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeplatinum: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    pokemon = sprite.asset
    pokemon_root = pokeplatinum / "res" / "pokemon"
    pokemon_dirname = pokemon.species.replace("-", "_")

    # Form order matches Platinum's pl_otherpoke and height_o archives.
    otherpoke_form_orders = {
        "arceus": (
            "base", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel",
            "mystery", "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark",
        ),
        "burmy": ("base", "sandy", "trash"),
        "castform": ("base", "sunny", "rainy", "snowy"),
        "cherrim": ("base", "sunny"),
        "deoxys": ("base", "attack", "defense", "speed"),
        "gastrodon": ("base", "east_sea"),
        "giratina": ("base", "origin"),
        "rotom": ("base", "heat", "wash", "frost", "fan", "mow"),
        "shaymin": ("base", "sky"),
        "shellos": ("base", "east_sea"),
        "unown": (
            "base", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
            "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z", "exc", "que",
        ),
        "wormadam": ("base", "sandy", "trash"),
    }  # fmt: skip

    otherpoke_height_layouts = {
        "arceus": (0x60, 1, 2),
        "burmy": (0x48, 1, 2),
        "castform": (0x40, 4, 1),
        "cherrim": (0x5C, 2, 1),
        "deoxys": (0x00, 1, 2),
        "gastrodon": (0x58, 2, 1),
        "giratina": (0x98, 1, 2),
        "rotom": (0x8C, 1, 2),
        "shaymin": (0x88, 1, 2),
        "shellos": (0x54, 2, 1),
        "unown": (0x08, 1, 2),
        "wormadam": (0x4E, 1, 2),
    }

    form_aliases = {
        "arceus-normal": "base",
        "arceus-unknown": "mystery",
        "burmy-plant": "base",
        "castform-normal": "base",
        "cherrim-overcast": "base",
        "cherrim-sunshine": "sunny",
        "deoxys-normal": "base",
        "gastrodon-east": "east_sea",
        "gastrodon-west": "base",
        "giratina-altered": "base",
        "rotom-normal": "base",
        "shaymin-land": "base",
        "shellos-east": "east_sea",
        "shellos-west": "base",
        "unown-a": "base",
        "unown-exclamation": "exc",
        "unown-question": "que",
        "wormadam-plant": "base",
    }

    is_front_sprite = PokemonCategory.is_front(sprite.category)

    sprite_view = "front" if is_front_sprite else "back"
    offset_view = 2 if is_front_sprite else 0
    palette_name = "shiny.pal" if PokemonCategory.is_shiny(sprite.category) else "normal.pal"

    if pokemon.variant == "female" or pokemon.species not in otherpoke_form_orders:
        assert pokemon.dex_number is not None
        species_dir = pokemon_root / pokemon_dirname
        source_path, gender_index = _regular_sprite_path(species_dir, pokemon.variant, sprite_view)
        palette_path = species_dir / palette_name
        sprite_data = json.loads((species_dir / "sprite_data.json").read_text())
        gender = "female" if gender_index == 0 else "male"
        height_offset = sprite_data["back"]["y_offset"][gender]
        assert isinstance(height_offset, int)
    else:
        form_order = otherpoke_form_orders[pokemon.species]
        if pokemon.variant is None:
            source_form = form_order[0]
        else:
            source_form = form_aliases.get(pokemon.slug, pokemon.variant)
        form_index = form_order.index(source_form)
        form_dir = pokemon_root / pokemon_dirname / "forms" / source_form
        source_path = form_dir / f"{sprite_view}.png"
        shared_palette_forms = {"deoxys": "base", "unown": "base"}
        palette_form = shared_palette_forms.get(pokemon.species, source_form)
        palette_path = form_dir.parent / palette_form / palette_name
        height_path = pokeplatinum / "res" / "prebuilt" / "poketool" / "pokegra" / "height_o.narc"
        height_start, facing_step, form_step = otherpoke_height_layouts[pokemon.species]
        height_member = height_start + offset_view // 2 * facing_step + form_index * form_step
        height_offset = NARC(height_path.read_bytes()).files[height_member][0]

    source = read_indexed_image(source_path)

    source.info["transparency"] = 0

    palette_source = read_jasc_palette(palette_path)
    palette = quantize_to_rgb555(palette_source, rgb555_conversion_method)

    if pokemon.species == "spinda" and is_front_sprite:
        patch_path = get_packaged_data() / "gen4-spinda-patches" / "all-versions.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    source = recolorize_image(source, palette)

    if PokemonCategory.is_back(sprite.category):
        source = shift_image_down(source, height_offset, background=0)

    left, _ = split_hstacked_frames(source)
    png_bytes = encode_indexed_rgb555(left, bits=4)

    return RenderedSprite(png_bytes)


def _regular_sprite_path(species_dir: Path, variant: str | None, facing: str) -> tuple[Path, int]:
    """Return the gender-specific sprite, falling back for female-only species."""
    female_path = species_dir / f"female_{facing}.png"
    if variant == "female":
        return female_path, 0

    male_path = species_dir / f"male_{facing}.png"
    if male_path.is_file() and male_path.stat().st_size:
        return male_path, 1

    return female_path, 0
