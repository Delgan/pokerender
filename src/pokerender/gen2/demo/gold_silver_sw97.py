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
from ..._support import CatalogFilter, PokemonSupport, SupportSpec, TrainerSupport
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)
from ...catalog import load_catalog


def _trainer_source_names() -> dict[str, str]:
    """Return Spaceworld source filenames keyed by catalog trainer slug."""
    return {
        "beauty": "beauty",
        "biker": "biker",
        "black-belt": "blackbelt",
        "blue": "blue",
        "bug-catcher": "bug_catcher_boy",
        "bugsy": "tsukushi",
        "burglar": "burglar",
        "cool-trainer-f": "professional_f",
        "cool-trainer-m": "professional_m",
        "engineer": "engineer",
        "falkner": "hayato",
        "firebreather": "firebreather",
        "fledgling": "fledgling",
        "fisherman": "fisher",
        "gama": "gama",
        "green": "green",
        "jasmine": "mikan",
        "juggler": "juggler",
        "kimono-girl": "kimonogirl",
        "kurt": "kurt",
        "lass": "lass",
        "medium": "medium",
        "morty": "enoki",
        "okera": "okera",
        "pokemaniac": "pokemaniac",
        "professor-oak": "oak",
        "protagonist": "protagonist",
        "rocket-grunt-m": "rocket_m",
        "school-kid-m": "schoolboy",
        "silver": "rival",
        "soldier": "soldier",
        "sportsman": "sportsman",
        "swimmer-f": "swimmer_f",
        "swimmer-m": "swimmer_m",
        "super-nerd": "supernerd",
        "teacher-f": "teacher_f",
        "teacher-m": "teacher_m",
        "twins": "twins",
        "whitney": "akane",
        "youngster": "youngster",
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
    trainer_source_names = _trainer_source_names()
    # fmt: off
    excluded = (
        "chikorita", "bayleef", "meganium", "cyndaquil", "quilava", "typhlosion", "totodile",
        "croconaw", "feraligatr", "sentret", "furret", "noctowl", "ledian", "spinarak",
        "ariados", "crobat", "chinchou", "lanturn", "togetic", "mareep", "azumarill",
        "sudowoodo", "hoppip", "skiploom", "jumpluff", "aipom", "sunkern", "sunflora", "yanma",
        "wooper", "quagsire", "misdreavus", "wobbuffet", "pineco", "forretress", "dunsparce",
        "gligar", "granbull", "qwilfish", "scizor", "shuckle", "heracross", "teddiursa",
        "ursaring", "slugma", "magcargo", "swinub", "piloswine", "corsola", "delibird",
        "mantine", "skarmory", "houndour", "phanpy", "stantler", "smeargle", "tyrogue",
        "smoochum", "elekid", "blissey", "raikou", "entei", "suicune", "larvitar", "pupitar",
        "tyranitar", "lugia", "celebi",
    )
    # fmt: on
    return SupportSpec(
        PokemonSupport(
            filter=CatalogFilter(max_gen=2, exclude=excluded, include_prototypes=True),
            categories=(
                PokemonCategory.FRONT_REGULAR,
                PokemonCategory.BACK_REGULAR,
                PokemonCategory.FRONT_SHINY,
                PokemonCategory.BACK_SHINY,
            ),
        ),
        TrainerSupport(
            filter=CatalogFilter(
                min_gen=2,
                max_gen=2,
                version="sw97",
                exclude=tuple(
                    trainer.slug
                    for trainer in load_catalog().trainers
                    if "sw97" in trainer.versions and trainer.slug not in trainer_source_names
                ),
                include_prototypes=True,
            ),
            categories=(TrainerCategory.FRONT,),
        ),
    )


def _render_trainer(
    sprite: TrainerSprite,
    source_root: Path,
    sgb_color: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    """Render one Spaceworld trainer portrait."""
    source_name = _trainer_source_names()[sprite.asset.slug]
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


@dispatch.declare
@require_supported(get_support_spec)
def render(
    sprite: PokemonSprite | TrainerSprite,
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
    species = sprite.asset.species.replace("-", "_")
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
