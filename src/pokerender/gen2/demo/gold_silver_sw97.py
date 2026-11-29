"""Renderer for the 1997 Gold and Silver Spaceworld prototype."""

__all__ = ["get_support_spec", "render"]

import re
from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod, rgb555_to_rgb888, rgb555_white_to_rgb888
from ..._image_decoding import read_binary_image, read_grayscale_image
from ..._image_encoding import (
    encode_grayscale_l2,
    encode_indexed_rgb555,
)
from ..._image_ops import (
    apply_transparency_mask,
    convert_grayscale_to_indexed,
    convert_indexed_to_grayscale,
    convert_indexed_to_grayscale_transparency,
    pad_image,
    recolorize_image,
)
from ..._palette import append_palette_color, read_named_rgb555_palette, replace_palette_color
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import PokemonCategory, PokemonSprite, TrainerCategory, TrainerSprite


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    excluded_pokemon = (
        "cyndaquil", "quilava", "typhlosion", "totodile", "croconaw", "feraligatr", "sentret",
        "furret", "chinchou", "lanturn", "togetic", "azumarill", "sudowoodo", "sunkern", "yanma",
        "wooper", "misdreavus", "pineco", "forretress", "dunsparce", "gligar", "granbull",
        "shuckle", "heracross", "teddiursa", "ursaring", "slugma", "magcargo", "swinub",
        "piloswine", "corsola", "stantler", "larvitar", "pupitar", "tyranitar", "lugia", "celebi",
    )  # fmt: skip
    included_pokemon = (
        "honooguma", "borubeaa", "dainabea", "kurusu", "akua", "akueria", "mikon", "monja",
        "jaranra", "shibirefugu", "gyopin", "manboo-1", "ikari", "gurotesu", "para", "animon",
        "hinaazu", "koonya", "rinrin", "berurun", "puchikoon", "taaban", "betobebii", "pudi",
        "baririina", "tsubomitto", "bomushikaa", "kotora", "raitora", "madaamu", "norowara",
        "kyonpan", "purakkusu", "urufuman", "waaurufu", "nameeru", "riifi",
    )  # fmt: skip
    included_trainers = (
        "beauty", "biker", "black-belt", "blue-placeholder", "bug-catcher",
        "bug-catcher-placeholder", "bugsy", "burglar", "camper-placeholder", "cool-trainer-f",
        "cool-trainer-m", "engineer", "ethan", "falkner", "firebreather", "fisherman", "fledgling",
        "jasmine", "juggler", "kimono-girl", "kurt", "lass", "medium", "morty", "pokemaniac",
        "pokemaniac-placeholder", "professor-oak", "rocket-grunt-m", "school-kid-m", "silver",
        "soldier", "sportsman", "super-nerd", "super-nerd-placeholder", "swimmer-f", "swimmer-m",
        "teacher-f", "teacher-m", "twins", "youngster",
    )  # fmt: skip

    pokemon_set = PokemonSet(gen=2, exclude=excluded_pokemon, include=included_pokemon)
    trainer_set = TrainerSet(gen=0, include=included_trainers)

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
    pokegold_spaceworld: Path,
    *,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one Gold/Silver Spaceworld '97 sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokegold_spaceworld: Path,
    *,
    gb_color_mode: GbColorMode,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    no_added_padding: bool,
    no_fixed_palette: bool,
) -> RenderedSprite:
    pokemon = sprite.asset

    # See https://tcrf.net/Proto:Pok%C3%A9mon_Gold_and_Silver/Spaceworld_1997_Demo/Pok%C3%A9mon
    aliases = {
        "aipom": "tail", "ariados": "twohead", "bayleef": "hanamogura", "blissey": "happy",
        "chikorita": "happa", "crobat": "x-ing", "delibird": "gift", "elekid": "elebaby",
        "entei": "en", "houndour": "devil", "hoppip": "haneko", "jumpluff": "wataneko",
        "ledian": "mitsuboshi", "mareep": "pachimee", "mantine": "haneei", "meganium": "hanaryu",
        "noctowl": "bobo", "phanpy": "paon", "qwilfish": "puku", "quagsire": "mizuuo",
        "raikou": "rai", "scizor": "scissors", "skarmory": "yoroidori", "skiploom": "poponeko",
        "smeargle": "painter", "smoochum": "lip", "spinarak": "kokumo", "suicune": "sui",
        "sunflora": "sunny", "tyrogue": "gong", "honooguma": "honoguma", "borubeaa": "volbear",
        "dainabea": "dynabear", "kurusu": "cruise", "akua": "aqua", "akueria": "aquaria",
        "manboo-1": "manbo1", "gurotesu": "grotesque", "hinaazu": "hinazu", "koonya": "kounya",
        "puchikoon": "puchicorn", "taaban": "turban", "betobebii": "betbaby", "pudi": "pudie",
        "baririina": "baririna", "bomushikaa": "bombseeker", "madaamu": "madame",
        "mr-mime": "mrmime", "purakkusu": "plucks", "urufuman": "warwolf", "waaurufu": "wolfman",
        "wobbuffet": "twinz", "nameeru": "nameil", "riifi": "leafy",
    }  # fmt: skip

    sprite_stem = aliases.get(pokemon.species, pokemon.species).replace("-", "_")

    if pokemon.species == "unown":
        species_src = pokegold_spaceworld / "gfx" / "pokemon" / f"unown_{pokemon.variant or 'a'}"
    else:
        species_src = pokegold_spaceworld / "gfx" / "pokemon" / sprite_stem

    if pokemon.species == "cleffa":
        palette_species = "PY"  # It uses the prototype name for some reason.
    else:
        palette_species = sprite_stem.upper()

    is_back = sprite.category in {PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY}
    is_shiny = sprite.category in {PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY}

    sprite_name = "back" if is_back else "front"
    source_path = species_src / f"{sprite_name}.png"

    grayscale = read_grayscale_image(source_path, bits=2)
    source = convert_grayscale_to_indexed(grayscale, mapping=[3, 2, 1, 0])

    if not no_added_transparency:
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_path = gen2_masks / "gold-silver-sw97" / sprite_name / f"{pokemon.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if not no_added_padding:
        offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
        background = 0 if no_added_transparency else 4
        source = pad_image(source, size=(56, 56), offset=offset, background=background)

    if gb_color_mode is not GbColorMode.DMG:
        palette_name = _resolve_palette_name(pokegold_spaceworld, palette_species)

        if is_shiny:
            palette_name = f"SHINY_{palette_name}"

        super_palette = pokegold_spaceworld / "data" / "sgb" / "super_palettes.asm"
        palette = read_named_rgb555_palette(super_palette, palette_name, rgb555_conversion_method)

        if palette_name == "SHINY_PINKMON" and not no_fixed_palette:
            # This RGB555 mock-up color is suggested by TCRF.net and matches BLUEMON's third color.
            fixed_pink = rgb555_to_rgb888((11, 15, 23), rgb555_conversion_method)
            palette = replace_palette_color(palette, color_index=2, color=fixed_pink)

        if not no_added_transparency:
            white = rgb555_white_to_rgb888(rgb555_conversion_method)
            palette = append_palette_color(palette, white)

        source = recolorize_image(source, palette)
    elif no_added_transparency:
        # Shiny status only changes the SGB palette: grayscale keeps the same pixel indices.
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
    pokegold_spaceworld: Path,
    *,
    gb_color_mode: GbColorMode,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
) -> RenderedSprite:
    # See https://tcrf.net/Proto:Pok%C3%A9mon_Gold_and_Silver/Spaceworld_1997_Demo#Trainer_Classes
    aliases = {
        "fisherman": "fisher",
        "professor-oak": "oak",
        "school-kid-m": "schoolboy",
        "black-belt": "blackbelt",
        "blue-placeholder": "green",
        "bug-catcher": "bug_catcher_boy",
        "bug-catcher-placeholder": "akane",
        "camper-placeholder": "okera",
        "ethan": "protagonist",
        "super-nerd-placeholder": "gama",
        "pokemaniac-placeholder": "blue",
        "bugsy": "tsukushi",
        "cool-trainer-f": "professional_f",
        "cool-trainer-m": "professional_m",
        "falkner": "hayato",
        "jasmine": "mikan",
        "kimono-girl": "kimonogirl",
        "morty": "enoki",
        "rocket-grunt-m": "rocket_m",
        "silver": "rival",
        "super-nerd": "supernerd",
    }

    sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))

    source_path = pokegold_spaceworld / "gfx" / "trainer" / f"{sprite_stem}.png"
    grayscale = read_grayscale_image(source_path, bits=2)
    source = convert_grayscale_to_indexed(grayscale, mapping=[3, 2, 1, 0])

    if not no_added_transparency:
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_path = gen2_masks / "gold-silver-sw97" / "trainer" / f"{sprite.asset.slug}.png"
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if gb_color_mode is not GbColorMode.DMG:
        super_palette = pokegold_spaceworld / "data" / "sgb" / "super_palettes.asm"
        palette = read_named_rgb555_palette(super_palette, "MEWMON", rgb555_conversion_method)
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


def _resolve_palette_name(source_root: Path, species: str) -> str:
    palette_source = source_root / "data" / "pokemon" / "palettes.asm"
    pattern = rf"db\s+PAL_([A-Z0-9_]+)\s*;\s*{re.escape(species)}\b"
    search = re.search(pattern, palette_source.read_text())
    assert search
    (palette_name,) = search.groups("")
    return palette_name
