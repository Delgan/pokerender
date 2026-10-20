"""Generation 2 palette helpers."""

from importlib.resources.abc import Traversable
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from .._rendering import Rgb555ConversionMethod, rgb555_to_rgb888, rgb888_to_rgb555


def read_rgb555_palette(path: Path | Traversable) -> tuple[tuple[int, int, int], ...]:
    """Read RGB555 colours from a Generation 2 palette file."""
    colors: list[tuple[int, int, int]] = []
    for line in path.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[0] == "RGB":
            colors.append(
                (
                    int(fields[1].rstrip(",")),
                    int(fields[2].rstrip(",")),
                    int(fields[3].rstrip(",")),
                )
            )

    if len(colors) != 2 or any(any(not 0 <= value <= 31 for value in color) for color in colors):
        raise ValueError(f"invalid RGB555 palette: {path}")
    return tuple(colors)


def build_palette(
    source: Image.Image,
    shiny: bool,
    palette_source: Path | Traversable,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> ImagePalette.ImagePalette:
    """Build a Generation 2 sprite palette."""
    if shiny:
        middle = tuple(
            rgb555_to_rgb888(color, rgb555_conversion_method)
            for color in read_rgb555_palette(palette_source)
        )
        colors = ((255, 255, 255), middle[0], middle[1], (0, 0, 0))
    else:
        raw = source.getpalette()
        if raw is None or len(raw) < 12:
            raise ValueError("expected a four-colour indexed Pokémon sprite")
        colors = tuple(
            rgb555_to_rgb888(
                rgb888_to_rgb555((raw[index], raw[index + 1], raw[index + 2])),
                rgb555_conversion_method,
            )
            for index in range(0, 12, 3)
        )

    # Index 4 is used for the transparent canvas background.
    return ImagePalette.ImagePalette(
        "RGB", bytes(component for color in (*colors, (255, 255, 255)) for component in color)
    )


def finalize_canvas_palette(
    canvas: Image.Image,
    palette: ImagePalette.ImagePalette,
    has_transparency: bool,
) -> None:
    """Match the output palette and transparency metadata to the canvas pixels."""
    canvas.info.pop("transparency", None)
    if has_transparency:
        canvas.info["transparency"] = 4
        return

    canvas.putdata([0 if index == 4 else index for index in canvas.getdata()])
    canvas.putpalette(palette.palette[:12])


def to_dmg_grayscale(canvas: Image.Image) -> Image.Image:
    """Convert a Generation 2 sprite to the DMG's four grayscale tones."""
    grayscale_values = (255, 170, 85, 0, 255) + (255,) * 251
    grayscale_palette = bytes(
        component for value in grayscale_values for component in (value, value, value)
    )
    grayscale_canvas = canvas.copy()
    grayscale_canvas.putpalette(grayscale_palette)
    rgba = grayscale_canvas.convert("RGBA")
    grayscale = rgba.getchannel("R")
    if "transparency" in grayscale_canvas.info:
        grayscale.putalpha(rgba.getchannel("A"))
    return grayscale


def encode_dmg_grayscale(canvas: Image.Image) -> bytes:
    """Encode a Generation 2 sprite with the DMG's four grayscale tones."""
    grayscale = to_dmg_grayscale(canvas)
    output = BytesIO()
    if grayscale.mode == "LA":
        grayscale.save(output, format="PNG", compress_level=9)
    else:
        grayscale.save(output, format="PNG", bits=2, compress_level=9)
    return output.getvalue()
