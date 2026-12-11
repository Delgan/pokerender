"""Generation 4 HeartGold and SoulSilver renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ndspy.narc import NARC
from ndspy.texture import NSBTX
from PIL.Image import Image

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_animated_indexed_rgb555, encode_indexed_rgb555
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
from ._follower_resolver import resolve_follower_model_index, resolve_shape_param_low
from ._nitro_graphics import decode_nsbtx_image, decode_nsbtx_palette


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=4)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_NORTH_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_WEST_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_EAST_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_SOUTH_REGULAR, pokemon_set),
        Support(PokemonCategory.FOLLOWER_NORTH_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_WEST_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_EAST_SHINY, pokemon_set),
        Support(PokemonCategory.FOLLOWER_SOUTH_SHINY, pokemon_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    no_animation: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one HeartGold or SoulSilver Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    no_animation: bool,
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

    follower_directions = {
        PokemonCategory.FOLLOWER_NORTH_REGULAR: 0,
        PokemonCategory.FOLLOWER_NORTH_SHINY: 0,
        PokemonCategory.FOLLOWER_SOUTH_REGULAR: 1,
        PokemonCategory.FOLLOWER_SOUTH_SHINY: 1,
        PokemonCategory.FOLLOWER_WEST_REGULAR: 2,
        PokemonCategory.FOLLOWER_WEST_SHINY: 2,
        PokemonCategory.FOLLOWER_EAST_REGULAR: 3,
        PokemonCategory.FOLLOWER_EAST_SHINY: 3,
    }

    shared_palette_forms = {"deoxys": "normal", "unown": "a"}
    gender_indices = {"female": 0, "male": 1}

    # The follower animations are composed from two different sprites A and B. However, they are
    # not simply alternating between each other. They follow a pattern that differs by species
    # and by moving direction.
    #
    # There exists basically two patterns: AA'BB' and A'A'BB. Here, A' and B' design a sprite with
    # a "bob effect" applied. This effect is just the image being shifted down by one pixel, thus
    # causing up to four distinct frames in total for an animation. The pattern chosen for each
    # species depends on their `shape_param_low` value: first one if `false`, second one otherwise.
    #
    # The "south" direction is a special case: the patterns are adjusted to AB'BA' and A'BBA'.
    #
    # The size of the sprites (32x32 for most species, 64x64 for "big" ones) has no effect on the
    # animation. However, some base sprites may touch the top or bottom borders of the image (thus
    # shifting the sprite cannot be done arbitrarily).
    #
    # For consistency, we use the first frame of the animation when generating a static sprite. This
    # means it can differs from the first image extracted, and may have a bob effect applied. The
    # downside is that the static pose of a few species lack spacing between the sprite and the
    # bottom image border, which is visually unpleasing.
    #
    # Last but not least, note that the game renders the sprites using a 3D billboard. Projection
    # and pixel rounding mean that the in-game rendering of the sprites will vary depending on the
    # follower's world position and camera. Bob shifting is inconsistent and sprites can be aliased.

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

        palette_index = 1 if sprite.category.is_shiny() else 0
        palette = decode_nsbtx_palette(resource, palette_index, rgb555_conversion_method)

        shape_param_low = resolve_shape_param_low(pokeheartgold, follower_index)

        direction = follower_directions[sprite.category]

        frame_0 = decode_nsbtx_image(resource, direction * 2)
        frame_1 = decode_nsbtx_image(resource, direction * 2 + 1)

        frame_0 = recolorize_image(frame_0, palette)
        frame_1 = recolorize_image(frame_1, palette)

        frames = _emulate_animation(frame_0, frame_1, shape_param_low, direction)
        durations = [(10, 60)] * len(frames)

        if no_animation:
            png_bytes = encode_indexed_rgb555(frames[0], bits=4)
        else:
            png_bytes = encode_animated_indexed_rgb555(frames, durations, bits=4)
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
            patch_path = get_packaged_data() / "gen4-spinda-patches" / "all-versions.png"
            patch = read_indexed_image(patch_path)
            source = apply_indexed_patch(source, patch)

        source = recolorize_image(source, palette)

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


def _emulate_animation(
    frame_0: Image, frame_1: Image, shape_param_low: bool, direction: int
) -> list[Image]:
    is_south = direction == 1

    shifted_0 = shift_image_down(frame_0, offset=1, background=0)
    if shape_param_low:
        if is_south:
            return [shifted_0, frame_1, frame_1, shifted_0]
        return [shifted_0, shifted_0, frame_1, frame_1]

    shifted_1 = shift_image_down(frame_1, offset=1, background=0)
    if is_south:
        return [frame_0, shifted_1, frame_1, shifted_0]
    return [frame_0, shifted_0, frame_1, shifted_1]
