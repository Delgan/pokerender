"""Shared image palette helpers."""

import re
from collections.abc import Iterable, Sequence
from importlib.resources.abc import Traversable
from itertools import batched

from PIL.Image import Image
from PIL.ImagePalette import ImagePalette

from ._color import (
    Rgb555ConversionMethod,
    rgb555_to_rgb888,
    rgb555_white_to_rgb888,
    rgb888_to_rgb555,
)


def _encode_palette(colors: Iterable[tuple[int, int, int]]) -> bytes:
    """Encode RGB colors as a flat palette byte sequence."""
    return bytes(component for color in colors for component in color)


def _decode_palette(data: Sequence[int]) -> tuple[tuple[int, int, int], ...]:
    """Decode a flat RGB palette byte sequence into colors."""
    return tuple((red, green, blue) for red, green, blue in batched(data, n=3, strict=True))


def get_image_palette(image: Image) -> ImagePalette:
    """Return the palette of an indexed image."""
    assert image.palette
    return image.palette


def read_jasc_palette(pal: Traversable) -> ImagePalette:
    """Read RGB colors from a JASC-PAL file."""
    lines = pal.read_text().splitlines()

    # Read specs here: https://liero.nl/lierohack/docformats/other-jasc.html
    assert lines[0] == "JASC-PAL"
    assert lines[1] == "0100"

    count = int(lines[2])
    triplets = (line.split() for line in lines[3 : 3 + count])
    colors = tuple((int(r), int(g), int(b)) for r, g, b in triplets)

    return ImagePalette(mode="RGB", palette=_encode_palette(colors))


def read_rgb555_2color_palette(pal: Traversable, method: Rgb555ConversionMethod) -> ImagePalette:
    """Read a two-color RGB555 file as a four-color RGB888 palette, adding white and black."""
    line_1, line_2 = pal.read_text().strip().splitlines()
    r1, g1, b1 = map(int, line_1.lstrip().removeprefix("RGB ").split(", "))
    r2, g2, b2 = map(int, line_2.lstrip().removeprefix("RGB ").split(", "))

    white = rgb555_white_to_rgb888(method)
    color_1 = rgb555_to_rgb888((r1, g1, b1), method)
    color_2 = rgb555_to_rgb888((r2, g2, b2), method)
    black = rgb555_to_rgb888((0, 0, 0), method)

    rgb888_colors = (white, color_1, color_2, black)
    return ImagePalette(mode="RGB", palette=_encode_palette(rgb888_colors))


def read_rgb555_asm_palette(
    pal: Traversable,
    table: str,
    name: str,
    method: Rgb555ConversionMethod,
    *,
    nth: int = 1,
) -> ImagePalette:
    """Read a RGB555 named palette from an assembly table and expand it to RGB888."""
    pattern = rf"^{re.escape(table)}::?[ \t]*\n(.*?)(?=^[A-Za-z_]\w*:|\Z)"
    match = re.search(pattern, pal.read_text(), re.M | re.S)
    assert match
    palette_lines = (line.partition(";") for line in match.group(1).splitlines())
    matches = [
        instruction
        for instruction, separator, comment in palette_lines
        if separator and instruction.lstrip().startswith("RGB ") and comment.strip() == name
    ]
    instruction = matches[nth - 1]
    values = map(int, instruction.strip().removeprefix("RGB ").split(","))
    rgb555_colors = batched(values, n=3, strict=True)
    rgb888_colors = (rgb555_to_rgb888((r, g, b), method) for r, g, b in rgb555_colors)
    return ImagePalette(mode="RGB", palette=_encode_palette(rgb888_colors))


def read_rgb555_super_palette(
    pal: Traversable,
    name: str,
    method: Rgb555ConversionMethod,
    *,
    nth: int = 1,
) -> ImagePalette:
    """Read a RGB555 SGB palette from an assembly table and expand it to RGB888."""
    return read_rgb555_asm_palette(pal, "SuperPalettes", name, method, nth=nth)


def read_rgb555_cgb_palette(
    pal: Traversable, name: str, method: Rgb555ConversionMethod
) -> ImagePalette:
    """Read a RGB555 GBC palette from an assembly table and expand it to RGB888."""
    return read_rgb555_asm_palette(pal, "CGBBasePalettes", name, method)


def decode_rgb555_2color_palette(data: bytes, method: Rgb555ConversionMethod) -> ImagePalette:
    """Decode packed RGB555 palette bytes into an RGB888 image palette."""
    value_1 = data[0] | data[1] << 8
    value_2 = data[2] | data[3] << 8

    r1, g1, b1 = value_1 & 0x1F, (value_1 >> 5) & 0x1F, (value_1 >> 10) & 0x1F
    r2, g2, b2 = value_2 & 0x1F, (value_2 >> 5) & 0x1F, (value_2 >> 10) & 0x1F

    white = rgb555_white_to_rgb888(method)
    color_1 = rgb555_to_rgb888((r1, g1, b1), method)
    color_2 = rgb555_to_rgb888((r2, g2, b2), method)
    black = rgb555_to_rgb888((0, 0, 0), method)

    rgb888_colors = (white, color_1, color_2, black)
    return ImagePalette(mode="RGB", palette=_encode_palette(rgb888_colors))


def quantize_to_rgb555(palette: ImagePalette, method: Rgb555ConversionMethod) -> ImagePalette:
    """Quantize an RGB palette to RGB555 and expand it back to RGB888."""
    assert palette.mode == "RGB"
    colors = _decode_palette(palette.palette)
    downsampled = (rgb888_to_rgb555(color) for color in colors)
    upsampled = (rgb555_to_rgb888(color, method) for color in downsampled)
    return ImagePalette(mode=palette.mode, palette=_encode_palette(upsampled))


def get_palette_color(palette: ImagePalette, color_index: int) -> tuple[int, int, int]:
    """Return an RGB color from a palette."""
    return _decode_palette(palette.palette)[color_index]


def replace_palette_color(
    palette: ImagePalette, color_index: int, color: tuple[int, int, int]
) -> ImagePalette:
    """Return a copy of a palette with one RGB color replaced."""
    colors = list(_decode_palette(palette.palette))
    colors[color_index] = color
    return ImagePalette(mode=palette.mode, palette=_encode_palette(colors))


def append_palette_color(palette: ImagePalette, color: tuple[int, int, int]) -> ImagePalette:
    """Return a copy of a palette with an RGB color appended."""
    return ImagePalette(mode=palette.mode, palette=bytes(palette.palette) + bytes(color))
