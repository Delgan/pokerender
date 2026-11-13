"""Generation 3 FireRed/LeafGreen renderer."""

__all__ = ["get_support_spec", "render"]

import re
from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_indexed_rgb555
from ..._image_ops import (
    apply_indexed_patch,
    recolorize_image,
    shift_image_down,
    split_stacked_frames,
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
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from ._item_icons_resolver import resolve_item_icon_paths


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

    pokemon_set = PokemonSet(gen=3, exclude=("deoxys-speed",))
    trainer_set = TrainerSet(gen=1, exclude=("jessie-and-james",), include=included_trainers)
    item_set = ItemSet(gen=3, exclude=("magma-emblem", "old-sea-map"))

    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
        Support(ItemCategory.ICON, item_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: Sprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one FireRed/LeafGreen sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    pokemon = sprite.asset
    species_stem = pokemon.species.replace("-", "_")
    species_src = pokefirered / "graphics" / "pokemon" / species_stem

    match pokemon.species, pokemon.variant:
        case "unown", "exclamation" | "question":
            palette_src = species_src
            sprite_src = species_src / f"{pokemon.variant}_mark"
        case "unown", variant:
            palette_src = species_src
            sprite_src = species_src / (variant or "a")
        case "castform", variant:
            palette_src = species_src / (variant or "normal")
            sprite_src = species_src / (variant or "normal")
        case _:
            palette_src = species_src
            sprite_src = species_src

    match sprite.category:
        case PokemonCategory.FRONT_REGULAR:
            sprite_stem, palette_name = "front", "normal"
        case PokemonCategory.BACK_REGULAR:
            sprite_stem, palette_name = "back", "normal"
        case PokemonCategory.FRONT_SHINY:
            sprite_stem, palette_name = "front", "shiny"
        case PokemonCategory.BACK_SHINY:
            sprite_stem, palette_name = "back", "shiny"
        case PokemonCategory.ICON:
            raise ValueError("Unsupported category")

    if pokemon.species == "deoxys" and pokemon.variant == "defense":
        sprite_stem += "_def"

    source_path = sprite_src / f"{sprite_stem}.png"

    raw_palette = read_jasc_palette(palette_src / f"{palette_name}.pal")
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    is_front = sprite.category in {PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY}

    source = read_indexed_image(source_path)

    if pokemon.species == "deoxys":
        crop_bottom = pokemon.variant in {"defense", "attack"}
        frames = split_stacked_frames(source)
        source = frames[1] if crop_bottom else frames[0]
    elif pokemon.species == "spinda" and is_front:
        overlay_path = get_packaged_data() / "gen3-spinda-patches" / "firered-leafgreen.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    if not is_front:
        if pokemon.species == "unown" and pokemon.variant is not None and pokemon.variant != "a":
            suffix = {
                "exclamation": "EMARK",
                "question": "QMARK",
            }.get(pokemon.variant, pokemon.variant.upper())
            offset = _resolve_back_sprite_offset(pokefirered, f"UNOWN_{suffix}")
        elif pokemon.species == "castform":
            offset = 0
        else:
            offset = _resolve_back_sprite_offset(pokefirered, species_stem.upper())

        source = shift_image_down(source, offset, background=0)

    source = recolorize_image(source, new_palette)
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


def _resolve_back_sprite_offset(pokefired: Path, species_stem: str) -> int:
    coordinates_path = pokefired / "src" / "data" / "pokemon_graphics" / "back_pic_coordinates.h"
    pattern = (
        rf"\[SPECIES_{re.escape(species_stem)}\]\s*=\s*\{{\s*"
        r"\.size\s*=\s*MON_COORDS_SIZE\(\d+,\s*\d+\),\s*"
        r"\.y_offset\s*=\s*(\d+),?\s*\}"
    )

    search = re.search(pattern, coordinates_path.read_text().replace("\n", ""))
    assert search
    return int(search.group(1))
