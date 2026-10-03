"""Renderer for the 1997 Gold and Silver Spaceworld prototype."""

import struct
import zlib
from pathlib import Path
from typing import cast

from PIL import Image

from .._rendering import RenderedSprite, require_supported
from .._support import Support, support_spec_from_matcher
from ..assets import AssetCategory, AssetFamily, PokemonCategory, PokemonRequest, SpriteRequest


def _encode_grayscale_2bit_png(image: Image.Image) -> bytes:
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
        checksum = zlib.crc32(contents) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + contents + struct.pack(">I", checksum)

    header = struct.pack(">IIBBBBB", width, height, 2, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scanlines, level=9))
        + chunk(b"IEND", b"")
    )


@support_spec_from_matcher
def get_support_spec(family: AssetFamily, category: AssetCategory) -> Support | None:
    """Return support constraints for a family/category, or None if unsupported."""
    # fmt: off
    excluded = (
        "chikorita", "bayleef", "meganium", "cyndaquil", "quilava", "typhlosion", "totodile",
        "croconaw", "feraligatr", "sentret", "furret", "noctowl", "ledian", "spinarak", "ariados",
        "crobat", "chinchou", "lanturn", "togetic", "mareep", "azumarill", "sudowoodo", "hoppip",
        "skiploom", "jumpluff", "aipom", "sunkern", "sunflora", "yanma", "wooper", "quagsire",
        "misdreavus", "wobbuffet", "pineco", "forretress", "dunsparce", "gligar", "granbull",
        "qwilfish", "scizor", "shuckle", "heracross", "teddiursa", "ursaring", "slugma", "magcargo",
        "swinub", "piloswine", "corsola", "delibird", "mantine", "skarmory", "houndour", "phanpy",
        "stantler", "smeargle", "tyrogue", "smoochum", "elekid", "blissey", "raikou", "entei",
        "suicune", "larvitar", "pupitar", "tyranitar", "lugia", "celebi",
    )
    # fmt: on
    match family, category:
        case AssetFamily.POKEMON, PokemonCategory.FRONT_REGULAR | PokemonCategory.BACK_REGULAR:
            return Support(max_gen=2, exclude=excluded, include_prototypes=True)
        case _:
            return None


@require_supported(get_support_spec)
def render(request: SpriteRequest, pokegold_spaceworld: Path) -> RenderedSprite:
    """Render one front or back sprite from the Spaceworld source graphics."""
    request = cast(PokemonRequest, request)
    is_back = request.category is PokemonCategory.BACK_REGULAR
    species = request.asset.species.replace("-", "_")
    if species == "unown":
        species = f"unown_{request.asset.variant or 'a'}"
    elif species == "mr_mime":
        species = "mrmime"
    sprite_name = "back" if is_back else "front"
    source_path = pokegold_spaceworld / "gfx" / "pokemon" / species / f"{sprite_name}.png"

    with Image.open(source_path) as source:
        source.load()
        if is_back:
            offset = (8, 8)
        else:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(source.width)
            if offset is None or source.width != source.height:
                raise ValueError(f"unsupported front sprite dimensions: {source_path}")

        canvas = Image.new("L", (56, 56), 255)
        canvas.paste(source.convert("L"), offset)

    return RenderedSprite(_encode_grayscale_2bit_png(canvas))
