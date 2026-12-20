"""Generation 1 Stadium renderer."""

__all__ = ["get_support_spec", "render"]

import struct
from pathlib import Path

from PIL import Image

from ..._color import Rgb555ConversionMethod, rgb555_to_rgb888
from ..._image_encoding import encode_truecolor_rgb5551
from ..._rendering import RenderedSprite, require_supported
from ..._support import PokemonSet, Support, SupportSpec
from ...assets import PokemonCategory, PokemonSprite


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    return SupportSpec(Support(PokemonCategory.ICON, PokemonSet(gen=1)))


@require_supported(get_support_spec)
def render(
    sprite: PokemonSprite,
    pokestadium: Path,
    stadium_n64: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Stadium icon."""
    assert sprite.asset.dex_number is not None
    icon_index = sprite.asset.dex_number - 1

    # Technically, the value should be extracted from "rom.yaml" at `pokemon_icons` entry.
    # However, parsing this file is **super** slow. Therefore, we just hardcode the value here.
    icon_data_offset = 0x820000

    with stadium_n64.open("rb") as rom:
        header_size = 0x10
        entry_size = 0x10
        offset = icon_data_offset + header_size + icon_index * entry_size

        rom.seek(offset)
        entry = rom.read(8)

        icon_offset, icon_size = struct.unpack(">II", entry)
        assert icon_size == 40 * 40 * 2

        rom.seek(icon_data_offset + icon_offset)
        icon_data = rom.read(icon_size)

    pixels = bytearray()
    for (pixel,) in struct.iter_unpack(">H", icon_data):
        red = (pixel >> 11) & 0x1F
        green = (pixel >> 6) & 0x1F
        blue = (pixel >> 1) & 0x1F
        alpha = 255 if pixel & 1 else 0
        color = rgb555_to_rgb888((red, green, blue), rgb555_conversion_method)
        pixels.extend((*color, alpha))

    image = Image.frombytes("RGBA", (40, 40), bytes(pixels))
    png_bytes = encode_truecolor_rgb5551(image)

    return RenderedSprite(png_bytes)
