"""Generation 3 Emerald renderer."""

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
    excluded_trainers = (
        # FRLG exclusive trainers.
        "bill", "blue", "cool-couple", "crush-girl", "crush-kin", "daisy", "mr-fuji", "painter",
        # RS only.
        "magma-admin-f",
    )  # fmt: skip

    excluded_deoxys = ("deoxys-defense", "deoxys-attack")
    excluded_castform = ("castform-rainy", "castform-snowy", "castform-sunny")
    pokemon_set = PokemonSet(gen=3, exclude=excluded_deoxys)
    pokemon_icon_set = PokemonSet(gen=3, exclude=(*excluded_deoxys, *excluded_castform))
    trainer_set = TrainerSet(gen=3, exclude=excluded_trainers)
    item_set = ItemSet(gen=3)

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
    pokeemerald: Path,
    *,
    no_animation: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Emerald sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeemerald: Path,
    *,
    no_animation: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    assert sprite.category not in (
        PokemonCategory.FOLLOWER_TOP_REGULAR,
        PokemonCategory.FOLLOWER_LEFT_REGULAR,
        PokemonCategory.FOLLOWER_RIGHT_REGULAR,
        PokemonCategory.FOLLOWER_BOTTOM_REGULAR,
        PokemonCategory.FOLLOWER_TOP_SHINY,
        PokemonCategory.FOLLOWER_LEFT_SHINY,
        PokemonCategory.FOLLOWER_RIGHT_SHINY,
        PokemonCategory.FOLLOWER_BOTTOM_SHINY,
    )

    pokemon = sprite.asset
    species_stem = pokemon.species.replace("-", "_")
    species_src = pokeemerald / "graphics" / "pokemon" / species_stem

    match sprite.category:
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.FRONT_SHINY:
            sprite_stem = "anim_front"
        case PokemonCategory.BACK_REGULAR | PokemonCategory.BACK_SHINY:
            sprite_stem = "back"
        case PokemonCategory.ICON:
            sprite_stem = "icon_speed" if pokemon.slug == "deoxys-speed" else "icon"

    sprite_src = palette_src = species_src

    if pokemon.species == "unown":
        variant = pokemon.variant or "a"
        mark_suffix = "_mark" if variant in {"exclamation", "question"} else ""
        sprite_src = species_src / f"{variant}{mark_suffix}"
    elif pokemon.species == "castform" and sprite.category is not PokemonCategory.ICON:
        variant = pokemon.variant or "normal"
        sprite_src = palette_src = species_src / variant

    source_path = sprite_src / f"{sprite_stem}.png"

    match sprite.category:
        case PokemonCategory.FRONT_SHINY | PokemonCategory.BACK_SHINY:
            palette_path = palette_src / "shiny.pal"
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.BACK_REGULAR:
            palette_path = palette_src / "normal.pal"
        case PokemonCategory.ICON:
            define_id = format_pokemon_icon_species_key(pokemon.species, pokemon.variant)
            palette_path = resolve_pokemon_icon_palette_path_by_define(pokeemerald, define_id)

    raw_palette = read_jasc_palette(palette_path)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    if sprite.category.is_front() and pokemon.species == "spinda":
        overlay_path = get_packaged_data() / "gen3-spinda-patches" / "emerald.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    if sprite.category is PokemonCategory.ICON and pokemon.slug == "deoxys-speed":
        source.info["transparency"] = 0

    if pokemon.species == "castform":
        source = source
    elif sprite.category.is_front() or (sprite.category.is_back() and pokemon.species == "deoxys"):
        top, bottom = split_vstacked_frames(source)
        source = bottom if pokemon.slug == "deoxys-speed" else top

    # Shifting down the back sprite is more faithful: it avoids the sprite appearing cropped
    # in the middle of the image. This matches the way the sprite is rendered in-game during
    # battles. We could add an option to control it (or re-use --no-added-padding), but I don't
    # think it's worth it. Front pics also have a documented offset for in-game battle, but we
    # prefer to use the canonical status page representation, which ignores it.
    if sprite.category.is_back():
        if pokemon.species == "unown" and pokemon.variant not in ("a", None):
            remap = {"exclamation": "EMARK", "question": "QMARK"}
            suffix = remap.get(pokemon.variant, pokemon.variant.upper())
            offset = resolve_back_sprite_offset(pokeemerald, f"UNOWN_{suffix}")
        elif pokemon.species == "castform":
            offset = 0
        else:
            offset = resolve_back_sprite_offset(pokeemerald, species_stem.upper())

        # Note that Deoxys is the only Pokémon whose re-positioning actually truncates a few pixels.
        # One row is trimmed on the "speed" form, and seven ones for the "normal" form.
        source = shift_image_down(source, offset, background=0)

    # Some PNG encoder could optimize away the palette and remove the unused indices.
    # However, we make the deliberate choice not to do this, and keep the entire 4-bit palette
    # since this accurately reflects the intended in-game data.
    source = recolorize_image(source, new_palette)

    if sprite.category is PokemonCategory.ICON:
        top, bottom = split_vstacked_frames(source)

        if no_animation:
            png_bytes = encode_indexed_rgb555(top, bits=4)
        else:
            # The frame durations are probably not super faithful.
            # The in-game delays depends on the Pokémon HPs (we could make it a parameter), and it
            # can be as fast as 6/60 seconds. Here, we use 10/60 to match existing PokeAPI icons.
            png_bytes = encode_animated_indexed_rgb555([top, bottom], [(10, 60), (10, 60)], bits=4)
    else:
        png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "anabel": "salon_maiden_anabel",
        "archie": "aqua_leader_archie",
        "brandon": "pyramid_king_brandon",
        "cool-trainer-f": "cooltrainer_f",
        "cool-trainer-m": "cooltrainer_m",
        "brawly": "leader_brawly",
        "drake": "elite_four_drake",
        "flannery": "leader_flannery",
        "greta": "arena_tycoon_greta",
        "glacia": "elite_four_glacia",
        "juan": "leader_juan",
        "lucy": "pike_queen_lucy",
        "magma-admin-m": "magma_admin",
        "maxie": "magma_leader_maxie",
        "noland": "factory_head_noland",
        "norman": "leader_norman",
        "phoebe": "elite_four_phoebe",
        "roxanne": "leader_roxanne",
        "spenser": "palace_maven_spenser",
        "sidney": "elite_four_sidney",
        "tate-and-liza": "leader_tate_and_liza",
        "tucker": "dome_ace_tucker",
        "wallace": "champion_wallace",
        "wattson": "leader_wattson",
        "winona": "leader_winona",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    if sprite.asset.slug == "professor-birch":
        source_path = pokeemerald / "graphics" / "birch_speech" / "birch.png"
    else:
        source_path = pokeemerald / "graphics" / "trainers" / "front_pics" / f"{sprite_stem}.png"

    # Most trainer palettes are extracted from the PNG directly.
    # There are an handful of JASC palettes paired with some trainers, though.
    # However, they match the PNG palette anyway. Thus, for sake of simplicity, we don't use them.
    source = read_indexed_image(source_path)
    raw_palette = get_image_palette(source)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: ItemSprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "auroraticket": "AURORA_TICKET",
        "dowsing-machine": "ITEMFINDER",
        "mysticticket": "MYSTIC_TICKET",
        "parcel": "OAKS_PARCEL",
        "rm-1-key": "ROOM_1_KEY",
        "rm-2-key": "ROOM_2_KEY",
        "rm-4-key": "ROOM_4_KEY",
        "rm-6-key": "ROOM_6_KEY",
        "x-defense": "X_DEFEND",
        "x-sp-atk": "X_SPECIAL",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    source_path, palette_path = resolve_item_icon_paths(pokeemerald, sprite_stem)

    raw_palette = read_jasc_palette(palette_path)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)
