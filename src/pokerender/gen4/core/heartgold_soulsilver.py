"""Generation 4 HeartGold and SoulSilver renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ndspy.narc import NARC
from ndspy.texture import NSBTX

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
from ..._palette import get_image_palette, quantize_to_rgb555
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec
from ...assets import PokemonCategory, PokemonSprite
from ._follower_resolver import resolve_follower_model_index
from ._nitro_graphics import decode_nsbtx_image, decode_nsbtx_palette


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=4)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_TOP_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_LEFT_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_RIGHT_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_BOTTOM_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_TOP_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_LEFT_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_RIGHT_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_BOTTOM_SHINY, pokemon_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one HeartGold or SoulSilver Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    pokemon = sprite.asset
    assert pokemon.dex_number is not None

    # Each form of a Pokémon has a specific height, and this data is packed separately.
    # This mapping gives us the position to retrieve in the lookup table depending on the form.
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
        "giratina": ("altered", "origin"),
        "pichu": ("normal", "spiky"),
        "rotom": ("normal", "oven", "washer", "fridge", "fan", "lawnmower"),
        "shaymin": ("land", "sky"),
        "shellos": ("west", "east"),
        "unown": (
            "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
            "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
            "exclamation_mark", "question_mark",
        ),
        "wormadam": ("plant", "sandy", "trash"),
    }  # fmt: skip

    # Again, specific forms has different layout to extract from "height_o.narc".
    otherpoke_height_layouts = {
        "arceus": (0x60, 1, 2),
        "burmy": (0x48, 1, 2),
        "castform": (0x40, 4, 1),
        "cherrim": (0x5C, 2, 1),
        "deoxys": (0x00, 1, 2),
        "gastrodon": (0x58, 2, 1),
        "giratina": (0x98, 1, 2),
        "pichu": (0x9C, 1, 2),
        "rotom": (0x8C, 1, 2),
        "shaymin": (0x88, 1, 2),
        "shellos": (0x54, 2, 1),
        "unown": (0x08, 1, 2),
        "wormadam": (0x4E, 1, 2),
    }

    otherpoke_form_aliases = {
        "arceus-unknown": "mystery",
        "castform-sunny": "sun",
        "castform-rainy": "rain",
        "castform-snowy": "ice",
        "cherrim-overcast": "normal",
        "pichu-spiky-eared": "spiky",
        "rotom-heat": "oven",
        "rotom-wash": "washer",
        "rotom-frost": "fridge",
        "rotom-mow": "lawnmower",
        "unown-exclamation": "exclamation_mark",
        "unown-question": "question_mark",
    }

    follower_form_orders = {
            "arceus": (
                "normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel",
                "mystery", "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark",
            ),
            "burmy": ("plant", "sandy", "trash"),
            "castform": ("normal", "sunny", "rainy", "snowy"),
            "cherrim": ("overcast", "sunshine"),
            "deoxys": ("normal", "attack", "defense", "speed"),
            "giratina": ("altered", "origin"),
            "pichu": ("normal", "spiky-eared"),
            "rotom": ("normal", "heat", "wash", "frost", "fan", "mow"),
            "shaymin": ("land", "sky"),
            "unown": (
                "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
                "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
                "exclamation_mark", "question_mark",
            ),
            "wormadam": ("plant", "sandy", "trash"),
        }  # fmt: skip

    follower_form_aliases = {
        "arceus-unknown": "mystery",
        "unown-exclamation": "exclamation_mark",
        "unown-question": "question_mark",
    }

    follower_texture_indices = {
        PokemonCategory.FOLLOWER_TOP_REGULAR: 0,
        PokemonCategory.FOLLOWER_LEFT_REGULAR: 4,
        PokemonCategory.FOLLOWER_RIGHT_REGULAR: 6,
        PokemonCategory.FOLLOWER_BOTTOM_REGULAR: 2,
        PokemonCategory.FOLLOWER_TOP_SHINY: 0,
        PokemonCategory.FOLLOWER_LEFT_SHINY: 4,
        PokemonCategory.FOLLOWER_RIGHT_SHINY: 6,
        PokemonCategory.FOLLOWER_BOTTOM_SHINY: 2,
    }

    shared_palette_forms = {"deoxys": "normal", "unown": "a"}
    gender_indices = {"female": 0, "male": 1}

    if sprite.category.is_follower():
        if pokemon.species in follower_form_orders:
            form_order = follower_form_orders[pokemon.species]
            form = follower_form_aliases.get(pokemon.slug, pokemon.variant) or form_order[0]
            form_index = form_order.index(form)
        else:
            form_index = 0

        follower_index = resolve_follower_model_index(
            pokeheartgold,
            pokemon.dex_number,
            form_index,
            pokemon.variant == "female",
        )

        mmodel_folder = pokeheartgold / "files" / "data" / "mmodel" / "mmodel"
        texture_path = mmodel_folder / f"mmodel_{297 + follower_index:08}.NSBTX"
        resource = NSBTX(texture_path.read_bytes())
        texture_index = follower_texture_indices[sprite.category]
        source = decode_nsbtx_image(resource, texture_index)
        palette_index = int(sprite.category.is_shiny())
        palette = decode_nsbtx_palette(resource, palette_index, rgb555_conversion_method)
    else:
        graphics = pokeheartgold / "files" / "poketool" / "pokegra"

        sprite_view = "front" if sprite.category.is_front() else "back"
        palette_view = "back" if sprite.category.is_shiny() else "front"
        offset_view = 2 if sprite.category.is_front() else 0

        if pokemon.variant == "female" or pokemon.species not in otherpoke_form_orders:
            assert pokemon.dex_number is not None
            species_dir = graphics / "pokegra" / f"{pokemon.dex_number:04}"
            source_path = _regular_sprite_path(species_dir, pokemon.variant, sprite_view)
            palette_path = _regular_palette_path(species_dir, palette_view)
            height_path = graphics / "height.narc"
            gender_index = gender_indices[source_path.parent.name]
            height_member = pokemon.dex_number * 4 + offset_view + gender_index
        else:
            form_order = otherpoke_form_orders[pokemon.species]
            if pokemon.variant is None:
                source_form = form_order[0]
            else:
                source_form = otherpoke_form_aliases.get(pokemon.slug, pokemon.variant)
            form_index = form_order.index(source_form)
            form_dir = graphics / "otherpoke" / pokemon.species
            source_path = form_dir / source_form / f"{sprite_view}.png"
            palette_form = shared_palette_forms.get(pokemon.species, source_form)
            palette_path = form_dir / palette_form / f"{palette_view}.png"
            height_path = graphics / "height_o.narc"
            height_start, facing_step, form_step = otherpoke_height_layouts[pokemon.species]
            height_member = height_start + offset_view // 2 * facing_step + form_index * form_step

        source = read_indexed_image(source_path)
        palette_source = read_indexed_image(palette_path)
        palette = quantize_to_rgb555(get_image_palette(palette_source), rgb555_conversion_method)

        if sprite.category.is_back():
            height_offset = NARC(height_path.read_bytes()).files[height_member][0]
            source = shift_image_down(source, height_offset, background=0)

    if pokemon.species == "spinda" and sprite.category.is_front():
        patch_path = get_packaged_data() / "gen4-spinda-patches" / "heartgold-soulsilver.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    source = recolorize_image(source, palette)

    if not sprite.category.is_follower():
        source, _ = split_hstacked_frames(source)

    png_bytes = encode_indexed_rgb555(source, bits=4)
    return RenderedSprite(png_bytes)


def _regular_sprite_path(species_dir: Path, variant: str | None, facing: str) -> Path:
    """Return the gender-specific source image, falling back for female-only species."""
    if variant == "female":
        return species_dir / "female" / f"{facing}.png"

    male_path = species_dir / "male" / f"{facing}.png"

    if male_path.stat().st_size:
        return male_path

    return species_dir / "female" / f"{facing}.png"


def _regular_palette_path(species_dir: Path, facing: str) -> Path:
    """Return the first non-empty palette source, matching the source packer."""
    # This matches the implementation in `make_pokegra.py`: check "female" first, then "male".
    female_path = species_dir / "female" / f"{facing}.png"
    if female_path.stat().st_size:
        return female_path
    return species_dir / "male" / f"{facing}.png"
