"""Renderer for the 1997 Gold and Silver Spaceworld prototype."""

__all__ = ["get_support_spec", "render"]

import re as _re
import struct as _struct
import zlib as _zlib
from io import BytesIO as _BytesIO
from pathlib import Path as _Path

from PIL import Image as _Image

from .. import _rendering, _support
from .. import assets as _assets


def _encode_grayscale_2bit_png(image: _Image.Image) -> bytes:
    """Encode a grayscale image as a 2-bit grayscale PNG."""
    width, height = image.size
    pixels = image.convert("L").tobytes()
    scanlines = bytearray()
    for y in range(height):
        scanlines.append(0)
        for x in range(0, width, 4):
            packed = 0
            for position in range(4):
                if x + position < width:
                    value = pixels[y * width + x + position]
                    level = (value * 3 + 127) // 255
                    packed |= level << (6 - position * 2)
            scanlines.append(packed)

    def chunk(kind: bytes, data: bytes) -> bytes:
        contents = kind + data
        checksum = _zlib.crc32(contents) & 0xFFFFFFFF
        return _struct.pack(">I", len(data)) + contents + _struct.pack(">I", checksum)

    header = _struct.pack(">IIBBBBB", width, height, 2, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", _zlib.compress(scanlines, level=9))
        + chunk(b"IEND", b"")
    )


def _sgb_palette_tables(
    source_root: _Path,
) -> tuple[dict[str, str], dict[str, tuple[tuple[int, int, int], ...]]]:
    """Read Pokémon palette assignments and RGB555 palettes from the source."""
    pokemon_palettes: dict[str, str] = {}
    palette_source = source_root / "data" / "pokemon" / "palettes.asm"
    for line in palette_source.read_text(encoding="ascii").splitlines():
        instruction, separator, comment = line.partition(";")
        match = _re.fullmatch(r"\s*db\s+PAL_([A-Z0-9_]+)\s*", instruction)
        if separator and match:
            pokemon_palettes[comment.strip().split()[0]] = match.group(1)

    super_palettes: dict[str, tuple[tuple[int, int, int], ...]] = {}
    palette_source = source_root / "data" / "sgb" / "super_palettes.asm"
    for line in palette_source.read_text(encoding="ascii").splitlines():
        instruction, separator, comment = line.partition(";")
        if not separator or not instruction.lstrip().startswith("RGB "):
            continue
        label = comment.strip().split()[0]
        values = tuple(int(value) for value in _re.findall(r"\d+", instruction))
        if len(values) != 12 or any(not 0 <= value <= 31 for value in values):
            raise ValueError(f"invalid RGB555 palette: {palette_source}")
        super_palettes[label] = tuple(
            (values[index], values[index + 1], values[index + 2]) for index in range(0, 12, 3)
        )

    return pokemon_palettes, super_palettes


def _sgb_palette_for_species(source_root: _Path, species: str) -> tuple[tuple[int, int, int], ...]:
    pokemon_palettes, super_palettes = _sgb_palette_tables(source_root)
    palette_name = pokemon_palettes.get(species)
    if palette_name is None:
        raise ValueError(f"no SGB palette assignment found for Pokémon species: {species}")
    palette = super_palettes.get(palette_name)
    if palette is None:
        raise ValueError(f"SGB palette {palette_name} not defined for Pokémon species: {species}")
    return palette


def _encode_sgb_png(
    image: _Image.Image,
    offset: tuple[int, int],
    palette: tuple[tuple[int, int, int], ...],
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod,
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
    canvas = _Image.new("P", size, 0)
    rgb_palette = bytes(
        channel
        for color in palette
        for channel in _rendering.rgb555_to_rgb888(color, rgb555_conversion_method)
    )
    canvas.putpalette(rgb_palette)
    if not no_added_padding:
        canvas.paste(indices, offset)

    output = _BytesIO()
    canvas.save(output, format="PNG", pnginfo=_rendering.sbit_555(), compress_level=9)
    return output.getvalue()


def get_support_spec() -> _support.SupportSpec[_assets.PokemonSprite]:
    """Return the renderer's sprite support specification."""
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
    return _support.SupportSpec(
        _support.PokemonSupport(
            filter=_support.CatalogFilter(max_gen=2, exclude=excluded, include_prototypes=True),
            categories=(
                _assets.PokemonCategory.FRONT_REGULAR,
                _assets.PokemonCategory.BACK_REGULAR,
            ),
        )
    )


@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.PokemonSprite,
    pokegold_spaceworld: _Path,
    *,
    sgb_color: bool = False,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
    no_added_padding: bool = False,
) -> _rendering.RenderedSprite:
    """Render one Silver/Gold SpaceWorld 97' sprite.

    Args:
        sprite: The Pokémon sprite.
        pokegold_spaceworld: Path to the Spaceworld source repository.
        sgb_color: Apply the source game's SGB palette when enabled.
        rgb555_conversion_method: Method for expanding RGB555 palette channels.
        no_added_padding: Keep the source sprite dimensions without placement padding.
    """
    is_back = sprite.category is _assets.PokemonCategory.BACK_REGULAR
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

    with _Image.open(source_path) as source:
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
            palette = _sgb_palette_for_species(pokegold_spaceworld, palette_species)
            return _rendering.RenderedSprite(
                _encode_sgb_png(source, offset, palette, rgb555_conversion_method, no_added_padding)
            )

        if no_added_padding:
            canvas = source.convert("L")
        else:
            canvas = _Image.new("L", (56, 56), 255)
            canvas.paste(source.convert("L"), offset)

    return _rendering.RenderedSprite(_encode_grayscale_2bit_png(canvas))
