"""Shared color types and RGB conversion helpers."""

from enum import Enum, auto
from typing import assert_never


class GbColorMode(Enum):
    """Game Boy color modes used by the renderers."""

    AUTO = auto()
    DMG = auto()
    SGB = auto()
    GBC = auto()


class Rgb555ConversionMethod(Enum):
    """Methods for expanding 5-bit RGB channels to 8 bits."""

    LEFT_SHIFT = auto()
    BIT_REPLICATION = auto()
    SCALE_TRUNCATE = auto()
    SCALE_ROUND = auto()


def rgb888_to_rgb555(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Convert RGB888 channels to the 5-bit values used by internal game palettes."""
    return color[0] // 8, color[1] // 8, color[2] // 8


def rgb555_to_rgb888(
    color: tuple[int, int, int], method: Rgb555ConversionMethod
) -> tuple[int, int, int]:
    """Convert RGB555 channels to RGB888 using the selected expansion method."""
    # 5 bits cannot be perfectly mapped to 8 bits. There exists multiple established conventions,
    # some favoring speed over precision, but none is universally preferred. Thus, we provide a
    # way to select the most appropriate. Some tools such as `gba-gfx`` and `rgbds` do not even
    # use the same formulae. See also: https://github.com/gbdev/rgbds/issues/1823
    # The `SCALE_ROUND` method is mathematically the most accurate.

    def convert(value: int) -> int:
        match method:
            case Rgb555ConversionMethod.LEFT_SHIFT:
                return value << 3
            case Rgb555ConversionMethod.BIT_REPLICATION:
                return (value << 3) | (value >> 2)
            case Rgb555ConversionMethod.SCALE_TRUNCATE:
                return value * 255 // 31
            case Rgb555ConversionMethod.SCALE_ROUND:
                return (value * 255 + 15) // 31
            case _:
                assert_never(method)

    return convert(color[0]), convert(color[1]), convert(color[2])


def rgb555_white_to_rgb888(method: Rgb555ConversionMethod) -> tuple[int, int, int]:
    """Convert RGB555 white to RGB888 using the selected expansion method."""
    return rgb555_to_rgb888((31, 31, 31), method)
