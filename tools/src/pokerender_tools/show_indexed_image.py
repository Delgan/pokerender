"""Display indexed, grayscale, and binary images in the terminal."""

from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import cast

import click
from PIL import Image
from rich.color import Color
from rich.console import Console
from rich.style import Style
from rich.text import Text

_PALETTE_COLUMNS = 16


def _rgb(value: int | tuple[int, ...]) -> tuple[int, int, int]:
    """Return the RGB888 color represented by a palette or grayscale value."""
    if isinstance(value, int):
        return value, value, value
    return value[0], value[1], value[2]


def _contrast_color(red: int, green: int, blue: int, muted: bool = False) -> Color:
    """Return a foreground with a small, hue-preserving contrast against an RGB color."""
    brightness = red * 299 + green * 587 + blue * 114
    target = 0 if brightness >= 128_000 else 255
    amount = 0.16 if muted else 0.25
    return Color.from_rgb(
        *(round(channel + (target - channel) * amount) for channel in (red, green, blue))
    )


def _transparent_indices(transparency: object, mode: str, rawmode: object) -> set[int]:
    """Return palette indices marked transparent by Pillow's tRNS metadata."""
    if mode == "P":
        if isinstance(transparency, int):
            return {transparency}
        if isinstance(transparency, (bytes, bytearray)):
            return {index for index, alpha in enumerate(transparency) if alpha < 255}
        return set()
    if not isinstance(transparency, int):
        return set()
    if mode == "1" or (mode == "L" and isinstance(rawmode, str) and rawmode in {"L;2", "L;4"}):
        maximum = _grayscale_maximum(mode, rawmode)
        return {transparency} if 0 <= transparency <= maximum else set()
    return {transparency}


def _grayscale_maximum(mode: str, rawmode: object) -> int:
    """Return the maximum raw grayscale sample for the image's mode and bit depth."""
    if mode == "1":
        return 1
    if isinstance(rawmode, str) and rawmode in {"L;2", "L;4"}:
        return (1 << int(rawmode.removeprefix("L;"))) - 1
    return 255


def _normalize_grayscale_pixels(pixels: list[int], maximum: int) -> list[int]:
    """Convert Pillow's expanded grayscale samples back to raw sample indices."""
    if maximum == 255:
        return pixels
    return [value * maximum // 255 for value in pixels]


def _palette(
    image: Image.Image, counts: Counter[int], rawmode: object
) -> tuple[list[int], dict[int, tuple[int, int, int]]]:
    """Return palette indices and RGB888 colors for an indexed or grayscale image."""
    if image.mode == "P":
        if image.palette is None:
            raise ValueError("indexed image has no palette")
        palette_mode, data = image.palette.getdata()
        channels = len(palette_mode)
        if palette_mode not in {"RGB", "RGBA", "L"} or len(data) % channels:
            raise ValueError(f"unsupported palette format: {palette_mode}")
        colors = {}
        for index in range(len(data) // channels):
            start = index * channels
            if palette_mode == "L":
                colors[index] = _rgb(data[start])
            else:
                colors[index] = _rgb(tuple(data[start : start + channels]))
        if any(index not in colors for index in counts):
            raise ValueError("image contains a pixel outside its palette")
        return list(colors), colors

    values = sorted(counts)
    if image.mode == "1":
        values = [0, 1]
    maximum = _grayscale_maximum(image.mode, rawmode)
    colors = {value: _rgb(value * 255 // maximum) for value in values}
    return values, colors


def _render_image(
    image: Image.Image,
    pixels: list[int],
    colors: dict[int, tuple[int, int, int]],
    console: Console,
) -> None:
    """Print each pixel as a two-character hexadecimal index on its color."""
    for y in range(image.height):
        line = Text()
        row = pixels[y * image.width : (y + 1) * image.width]
        for x, index in enumerate(row):
            red, green, blue = colors[index]
            line.append(
                f"{index:02x}",
                style=Style(
                    color=_contrast_color(red, green, blue, muted=(x + y) % 2 == 1),
                    bgcolor=Color.from_rgb(red, green, blue),
                ),
            )
        console.print(line)


def _render_palette(
    indices: list[int],
    colors: dict[int, tuple[int, int, int]],
    counts: Counter[int],
    transparent: set[int],
    console: Console,
) -> None:
    """Print color swatches with their indices and pixel counts beneath."""
    count_width = max(3, max((len(str(counts[index])) for index in indices), default=1))
    cell_width = count_width
    for offset in range(0, len(indices), _PALETTE_COLUMNS):
        row = Text()
        count_row = Text(style=Style(dim=True))
        for index in indices[offset : offset + _PALETTE_COLUMNS]:
            red, green, blue = colors[index]
            token = f"{index:02x}" + ("*" if index in transparent else "")
            row.append(
                f"{token:>{cell_width}}",
                style=Style(
                    color="black" if red * 299 + green * 587 + blue * 114 >= 128_000 else "white",
                    bgcolor=Color.from_rgb(red, green, blue),
                ),
            )
            row.append(" ")
            count_row.append(f"{counts[index]:>{cell_width}} ")
        console.print(row)
        console.print(count_row)


def show_indexed_image(path: Path, console: Console | None = None) -> None:
    """Display a P, L, or 1-mode image, its palette, and per-color pixel counts."""
    console = console or Console()
    with Image.open(path) as image:
        if image.mode not in {"P", "L", "1"}:
            raise ValueError(f"unsupported image mode {image.mode!r}; expected P, L, or 1")

        transparency = image.info.get("transparency") if image.format == "PNG" else None
        tiles = getattr(image, "tile", ())
        rawmode = tiles[0].args if tiles else None
        transparent = _transparent_indices(transparency, image.mode, rawmode)
        pixels = [int(value) for value in cast(Iterable[int], image.getdata())]
        if image.mode != "P":
            pixels = _normalize_grayscale_pixels(pixels, _grayscale_maximum(image.mode, rawmode))
        counts = Counter(pixels)
        indices, colors = _palette(image, counts, rawmode)
        if image.mode != "P":
            indices = sorted(set(indices) | transparent)
            maximum = _grayscale_maximum(image.mode, rawmode)
            colors.update({index: _rgb(index * 255 // maximum) for index in transparent})

        _render_image(image, pixels, colors, console)
        console.print()
        _render_palette(indices, colors, counts, transparent, console)


@click.command(name="show-indexed-image")
@click.argument("path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
def command(path: Path) -> None:
    """Show an indexed, grayscale, or binary image in the terminal."""
    try:
        show_indexed_image(path)
    except (OSError, ValueError) as error:
        raise click.ClickException(str(error)) from error
