"""Generation 1 Stadium renderer."""

__all__ = ["get_support_spec", "render"]

import struct
from io import BytesIO
from pathlib import Path

import yaml
from PIL import Image

from .._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    sbit_5551,
)
from .._support import CatalogFilter, PokemonSupport, SupportSpec
from ..assets import PokemonCategory, PokemonSprite


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    return SupportSpec(
        PokemonSupport(
            filter=CatalogFilter(max_gen=1),
            categories=(PokemonCategory.ICON,),
        )
    )


@require_supported(get_support_spec)
def render(
    sprite: PokemonSprite,
    pokestadium: Path,
    stadium_n64: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Stadium icon."""
    icon_index = sprite.asset.dex_number - 1

    icon_data_offset = _get_icon_data_offset(pokestadium)

    with stadium_n64.open("rb") as rom:
        header_size = 0x10
        entry_size = 0x10
        offset = icon_data_offset + header_size + icon_index * entry_size

        rom.seek(offset)
        entry = rom.read(8)

        icon_offset, icon_size = struct.unpack(">II", entry)

        rom.seek(icon_data_offset + icon_offset)
        icon_data = rom.read(icon_size)

    pixels = bytearray()
    for (pixel,) in struct.iter_unpack(">H", icon_data):
        color = rgb555_to_rgb888(
            ((pixel >> 11) & 0x1F, (pixel >> 6) & 0x1F, (pixel >> 1) & 0x1F),
            rgb555_conversion_method,
        )
        pixels.extend((*color, 255 if pixel & 1 else 0))

    image = Image.frombytes("RGBA", (40, 40), bytes(pixels))
    buffer = BytesIO()
    image.save(buffer, format="PNG", pnginfo=sbit_5551(), compress_level=9)
    return RenderedSprite(buffer.getvalue())


def _get_icon_data_offset(stadium_n64: Path) -> int:
    segmentation_manifest = stadium_n64 / "yamls" / "us" / "rom.yaml"
    with segmentation_manifest.open() as file:
        segments = yaml.safe_load(file)
    pokemon_icons = next(
        segment
        for segment in segments
        if isinstance(segment, dict) and segment.get("name") == "pokemon_icons"
    )
    icon_data_start = pokemon_icons["start"]
    assert isinstance(icon_data_start, int)
    return icon_data_start
