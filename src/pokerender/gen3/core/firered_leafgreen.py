"""Generation 3 FireRed/LeafGreen renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_animated_indexed_rgb555, encode_indexed_rgb555
from ..._image_ops import (
    apply_indexed_patch,
    recolorize_image,
    shift_image_down,
    split_vstacked_frames,
)
from ..._palette import get_image_palette, quantize_to_rgb555, read_jasc_palette
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import ItemSet, PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    ItemCategory,
    ItemSprite,
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)
from ._back_offset_resolver import resolve_back_sprite_offset
from ._item_icons_resolver import resolve_item_icon_paths
from ._pokemon_icons_resolver import (
    format_pokemon_icon_species_key,
    resolve_pokemon_icon_palette_path_by_define,
)


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite | ItemSprite]:
    """Return the renderer's sprite support specification."""
    included_trainers = (
        # The FRLG remakes are not limited to GEN I sprites.
        # The game sources embed all other RSE sprites, but are unavailable in-game.
        # May and Brendan can be seen in-game during Link battles.
        "aroma-lady", "bill",  "brendan", "cool-couple", "crush-girl", "crush-kin", "daisy", "lady",
        "leaf", "may", "mr-fuji", "painter", "pokemon-breeder-f", "pokemon-ranger-f",
        "pokemon-ranger-m", "psychic-f", "red", "rocket-grunt-f", "ruin-maniac", "sis-and-bro",
        "swimmer-f", "tuber-f", "twins", "young-couple",
    )  # fmt: skip

    excluded_deoxys = ("deoxys-speed",)
    excluded_castform = ("castform-rainy", "castform-snowy", "castform-sunny")
    pokemon_set = PokemonSet(gen=3, exclude=excluded_deoxys)
    pokemon_icon_set = PokemonSet(gen=3, exclude=(*excluded_deoxys, *excluded_castform))
    trainer_set = TrainerSet(gen=1, exclude=("jessie-and-james",), include=included_trainers)
    item_set = ItemSet(gen=3, exclude=("magma-emblem", "old-sea-map"))

    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(PokemonCategory.ICON, pokemon_icon_set),
        Support(TrainerCategory.FRONT, trainer_set),
        Support(ItemCategory.ICON, item_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite | ItemSprite,
    pokefirered: Path,
    *,
    no_animation: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one FireRed/LeafGreen sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokefirered: Path,
    *,
    no_animation: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    assert sprite.category not in (
        PokemonCategory.FOLLOWER_NORTH_REGULAR,
        PokemonCategory.FOLLOWER_WEST_REGULAR,
        PokemonCategory.FOLLOWER_EAST_REGULAR,
        PokemonCategory.FOLLOWER_SOUTH_REGULAR,
        PokemonCategory.FOLLOWER_NORTH_SHINY,
        PokemonCategory.FOLLOWER_WEST_SHINY,
        PokemonCategory.FOLLOWER_EAST_SHINY,
        PokemonCategory.FOLLOWER_SOUTH_SHINY,
    )

    pokemon = sprite.asset
    species_stem = pokemon.species.replace("-", "_")
    species_src = pokefirered / "graphics" / "pokemon" / species_stem

    match sprite.category:
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.FRONT_SHINY:
            sprite_stem = "front"
        case PokemonCategory.BACK_REGULAR | PokemonCategory.BACK_SHINY:
            sprite_stem = "back"
        case PokemonCategory.ICON:
            sprite_stem = "icon"

    sprite_src = palette_src = species_src

    if pokemon.species == "unown":
        variant = pokemon.variant or "a"
        mark_suffix = "_mark" if variant in {"exclamation", "question"} else ""
        sprite_src = species_src / f"{variant}{mark_suffix}"

    if sprite.category is PokemonCategory.ICON:
        if pokemon.species == "deoxys" and pokemon.variant in {"attack", "defense"}:
            sprite_stem = f"icon_{pokemon.variant}"
    elif pokemon.species == "castform":
        variant = pokemon.variant or "normal"
        sprite_src = palette_src = species_src / variant
    elif pokemon.species == "deoxys" and pokemon.variant == "defense":
        sprite_stem += "_def"

    source_path = sprite_src / f"{sprite_stem}.png"

    match sprite.category:
        case PokemonCategory.FRONT_SHINY | PokemonCategory.BACK_SHINY:
            palette_path = palette_src / "shiny.pal"
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.BACK_REGULAR:
            palette_path = palette_src / "normal.pal"
        case PokemonCategory.ICON:
            define_id = format_pokemon_icon_species_key(pokemon.species, pokemon.variant)
            palette_path = resolve_pokemon_icon_palette_path_by_define(pokefirered, define_id)

    raw_palette = read_jasc_palette(palette_path)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    if pokemon.species == "deoxys" and sprite.category is not PokemonCategory.ICON:
        crop_bottom = pokemon.variant in {"defense", "attack"}
        top, bottom = split_vstacked_frames(source)
        source = bottom if crop_bottom else top

    if pokemon.species == "spinda" and sprite.category.is_front():
        overlay_path = get_packaged_data() / "gen3-spinda-patches" / "firered-leafgreen.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    if sprite.category.is_back():
        if pokemon.species == "unown" and pokemon.variant not in ("a", None):
            remap = {"exclamation": "EMARK", "question": "QMARK"}
            suffix = remap.get(pokemon.variant, pokemon.variant.upper())
            offset = resolve_back_sprite_offset(pokefirered, f"UNOWN_{suffix}")
        elif pokemon.species == "castform":
            offset = 0
        else:
            offset = resolve_back_sprite_offset(pokefirered, species_stem.upper())

        source = shift_image_down(source, offset, background=0)

    source = recolorize_image(source, new_palette)

    if sprite.category is PokemonCategory.ICON:
        top, bottom = split_vstacked_frames(source)

        if no_animation:
            png_bytes = encode_indexed_rgb555(top, bits=4)
        else:
            png_bytes = encode_animated_indexed_rgb555([top, bottom], [(10, 60), (10, 60)], bits=4)
    else:
        png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "agatha": "elite_four_agatha",
        "blaine": "leader_blaine",
        "blue": "rival_early",
        "blue-champion": "champion_rival",
        "blue-early": "rival_early",
        "blue-late": "rival_late",
        "brendan": "ruby_sapphire_brendan",
        "brock": "leader_brock",
        "bruno": "elite_four_bruno",
        "erika": "leader_erika",
        "gambler": "gamer",
        "giovanni": "leader_giovanni",
        "koga": "leader_koga",
        "lance": "elite_four_lance",
        "lorelei": "elite_four_lorelei",
        "lt-surge": "leader_lt_surge",
        "may": "ruby_sapphire_may",
        "misty": "leader_misty",
        "pokemon-breeder-f": "pokemon_breeder",
        "sabrina": "leader_sabrina",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    if sprite_stem in {"bill", "daisy", "mr_fuji"}:
        frame_checker = pokefirered / "graphics" / "fame_checker"
        source_path = frame_checker / f"{sprite_stem}.png"
        source = read_indexed_image(source_path)
        raw_palette = get_image_palette(source)
    else:
        trainers = pokefirered / "graphics" / "trainers"
        source_path = trainers / "front_pics" / f"{sprite_stem}_front_pic.png"
        palette_path = trainers / "palettes" / f"{sprite_stem}.pal"
        raw_palette = read_jasc_palette(palette_path)
        source = read_indexed_image(source_path)

    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: ItemSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "auroraticket": "aurora_ticket",
        "dowsing-machine": "itemfinder",
        "mysticticket": "mystic_ticket",
        "parcel": "oaks_parcel",
        "rm-1-key": "room_1_key",
        "rm-2-key": "room_2_key",
        "rm-4-key": "room_4_key",
        "rm-6-key": "room_6_key",
        "x-defense": "x_defend",
        "x-sp-atk": "x_special",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    source_path, palette_path = resolve_item_icon_paths(pokefirered, sprite_stem)

    raw_palette = read_jasc_palette(palette_path)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)
