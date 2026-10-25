"""Renderer for the 1997 Gold and Silver Spaceworld prototype."""

__all__ = ["get_support_spec", "render"]

import re
from io import BytesIO
from pathlib import Path

from PIL import Image

from ... import _dispatch as dispatch
from ..._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    sbit_555,
)
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import PokemonCategory, PokemonSprite, Sprite, TrainerCategory, TrainerSprite


def _trainer_source_names() -> dict[str, str]:
    """Return trainer filename overrides for names that differ from their slugs."""
    return {
        "fisherman": "fisher",
        "professor-oak": "oak",
        "school-kid-m": "schoolboy",
        "black-belt": "blackbelt",
        "blue": "green",
        "bug-catcher": "bug_catcher_boy",
        "bug-catcher-placeholder": "akane",
        "camper-placeholder": "okera",
        "ethan": "protagonist",
        "pokefan-m-placeholder": "gama",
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


def _encode_grayscale_2bit_png(image: Image.Image) -> bytes:
    """Encode a grayscale image as a 2-bit grayscale PNG."""
    grayscale = image.convert("L")
    output = BytesIO()
    grayscale.save(output, format="PNG", bits=2, compress_level=9)
    return output.getvalue()


def _sgb_palette_tables(
    source_root: Path,
) -> tuple[dict[str, str], dict[str, tuple[tuple[int, int, int], ...]]]:
    """Read Pokémon palette assignments and RGB555 palettes from the source."""
    pokemon_palettes: dict[str, str] = {}
    palette_source = source_root / "data" / "pokemon" / "palettes.asm"
    for line in palette_source.read_text(encoding="ascii").splitlines():
        instruction, separator, comment = line.partition(";")
        match = re.fullmatch(r"\s*db\s+PAL_([A-Z0-9_]+)\s*", instruction)
        if separator and match:
            pokemon_palettes[comment.strip().split()[0]] = match.group(1)

    super_palettes: dict[str, tuple[tuple[int, int, int], ...]] = {}
    palette_source = source_root / "data" / "sgb" / "super_palettes.asm"
    for line in palette_source.read_text(encoding="ascii").splitlines():
        instruction, separator, comment = line.partition(";")
        if not separator or not instruction.lstrip().startswith("RGB "):
            continue
        label = comment.strip().split()[0]
        values = tuple(int(value) for value in re.findall(r"\d+", instruction))
        if len(values) != 12 or any(not 0 <= value <= 31 for value in values):
            raise ValueError(f"invalid RGB555 palette: {palette_source}")
        super_palettes[label] = tuple(
            (values[index], values[index + 1], values[index + 2]) for index in range(0, 12, 3)
        )

    return pokemon_palettes, super_palettes


def _sgb_palette_for_species(
    source_root: Path, species: str, shiny: bool, no_fixed_palette: bool
) -> tuple[tuple[int, int, int], ...]:
    pokemon_palettes, super_palettes = _sgb_palette_tables(source_root)
    palette_name = pokemon_palettes.get(species)
    if palette_name is None:
        raise ValueError(f"no SGB palette assignment found for Pokémon species: {species}")
    if shiny:
        palette_name = f"SHINY_{palette_name}"
    palette = super_palettes.get(palette_name)
    if palette is None:
        raise ValueError(f"SGB palette {palette_name} not defined for Pokémon species: {species}")
    if palette_name == "SHINY_PINKMON" and not no_fixed_palette:
        palette = (palette[0], palette[1], (11, 15, 23), palette[3])
    return palette


def _encode_sgb_png(
    image: Image.Image,
    offset: tuple[int, int],
    palette: tuple[tuple[int, int, int], ...],
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_padding: bool = False,
) -> bytes:
    """Encode source pixel indices with the RGB555 SGB palette."""
    grayscale = image.convert("L")
    colors = grayscale.getcolors(maxcolors=256)
    if colors is None or any(value not in (0, 85, 170, 255) for _, value in colors):
        raise ValueError("expected source sprite pixels at the four DMG grayscale levels")

    # The source's grayscale brightness order is opposite to its 2bpp palette indices.
    indices = grayscale.point([3 - value // 85 for value in range(256)])
    size = image.size if no_added_padding else (56, 56)
    canvas = Image.new("P", size, 0)
    rgb_palette = bytes(
        channel
        for color in palette
        for channel in rgb555_to_rgb888(color, rgb555_conversion_method)
    )
    canvas.putpalette(rgb_palette)
    canvas.paste(indices, offset)

    output = BytesIO()
    canvas.save(output, format="PNG", pnginfo=sbit_555(), bits=2, compress_level=9)
    return output.getvalue()


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    # fmt: off
    excluded_pokemon = (
        "cyndaquil", "quilava", "typhlosion", "totodile", "croconaw", "feraligatr", "sentret",
        "furret", "chinchou", "lanturn", "togetic", "azumarill", "sudowoodo", "sunkern", "yanma",
        "wooper", "misdreavus", "pineco", "forretress", "dunsparce", "gligar", "granbull",
        "shuckle", "heracross", "teddiursa", "ursaring", "slugma", "magcargo", "swinub",
        "piloswine", "corsola", "stantler", "larvitar", "pupitar", "tyranitar", "lugia", "celebi",
    )
    included_pokemon = (
        "honooguma", "borubeaa", "dainabea", "kurusu", "akua", "akueria", "mikon", "monja",
        "jaranra", "shibirefugu", "gyopin", "manboo-1", "ikari", "gurotesu", "para", "animon",
        "hinaazu", "koonya", "rinrin", "berurun", "puchikoon", "taaban", "betobebii", "pudi",
        "baririina", "tsubomitto", "bomushikaa", "kotora", "raitora", "madaamu", "norowara",
        "kyonpan", "purakkusu", "urufuman", "waaurufu", "nameeru", "riifi",
    )
    included_trainers = (
        "beauty", "biker", "black-belt", "blue", "bug-catcher", "bug-catcher-placeholder",
        "bugsy", "burglar", "camper-placeholder", "cool-trainer-f", "cool-trainer-m", "engineer",
        "ethan", "falkner", "firebreather", "fisherman", "fledgling", "jasmine", "juggler",
        "kimono-girl", "kurt", "lass", "medium", "morty", "pokefan-m-placeholder", "pokemaniac",
        "pokemaniac-placeholder", "professor-oak",  "rocket-grunt-m", "school-kid-m",
        "silver", "soldier", "sportsman", "super-nerd", "swimmer-f", "swimmer-m", "teacher-f",
        "teacher-m", "twins", "youngster",
    )
    # fmt: on
    pokemon_set = PokemonSet(gen=2, exclude=excluded_pokemon, include=included_pokemon)
    trainer_set = TrainerSet(gen=0, include=included_trainers)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


def _render_trainer(
    sprite: TrainerSprite,
    source_root: Path,
    sgb_color: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    """Render one Spaceworld trainer portrait."""
    source_name = _trainer_source_names().get(
        sprite.asset.slug, sprite.asset.slug.replace("-", "_")
    )
    source_path = source_root / "gfx" / "trainer" / f"{source_name}.png"
    with Image.open(source_path) as source:
        source.load()
        if source.size != (56, 56):
            raise ValueError(f"expected a 56x56 trainer sprite: {source_path}")
        if sgb_color:
            _, super_palettes = _sgb_palette_tables(source_root)
            return RenderedSprite(
                _encode_sgb_png(
                    source,
                    (0, 0),
                    super_palettes["MEWMON"],
                    rgb555_conversion_method,
                )
            )
        return RenderedSprite(_encode_grayscale_2bit_png(source))


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: Sprite,
    pokegold_spaceworld: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one Silver/Gold SpaceWorld 97' sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokegold_spaceworld: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_padding: bool = False,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    is_back = sprite.category.startswith("back-")
    is_shiny = sprite.category.endswith("-shiny")
    # fmt: off
    pokemon_source_names = {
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
        "purakkusu": "plucks", "urufuman": "warwolf", "waaurufu": "wolfman", "wobbuffet": "twinz",
        "nameeru": "nameil", "riifi": "leafy",
    }
    # fmt: on
    species = pokemon_source_names.get(sprite.asset.species, sprite.asset.species).replace("-", "_")
    palette_species = species.upper()
    if species == "unown":
        species = f"unown_{sprite.asset.variant or 'a'}"
    elif species == "mr_mime":
        species = "mrmime"
        palette_species = "MRMIME"
    elif species == "cleffa":
        palette_species = "PY"  # The palette table retains its prototype name.
    sprite_name = "back" if is_back else "front"
    source_path = pokegold_spaceworld / "gfx" / "pokemon" / species / f"{sprite_name}.png"

    with Image.open(source_path) as source:
        source.load()
        if no_added_padding:
            offset = (0, 0)
        elif is_back:
            offset = (8, 8)
        else:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(source.width)
            if offset is None or source.width != source.height:
                raise ValueError(f"unsupported front sprite dimensions: {source_path}")

        if sgb_color:
            palette = _sgb_palette_for_species(
                pokegold_spaceworld, palette_species, is_shiny, no_fixed_palette
            )
            return RenderedSprite(
                _encode_sgb_png(source, offset, palette, rgb555_conversion_method, no_added_padding)
            )

        if no_added_padding:
            canvas = source.convert("L")
        else:
            canvas = Image.new("L", (56, 56), 255)
            canvas.paste(source.convert("L"), offset)

    return RenderedSprite(_encode_grayscale_2bit_png(canvas))


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokegold_spaceworld: Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    return _render_trainer(
        sprite,
        pokegold_spaceworld,
        sgb_color,
        rgb555_conversion_method,
    )
