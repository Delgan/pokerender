"""Private Nintendo DS NCGR, NCLR, and NSBTX decoders."""

from pathlib import Path

from ndspy.texture import NSBTX
from PIL import Image
from PIL.ImagePalette import ImagePalette

from ..._color import Rgb555ConversionMethod, rgb555_to_rgb888


def decode_ncgr_image(path: Path) -> Image.Image:
    """Decode a scanned, back-to-front-encoded 4bpp NCGR image."""
    ncgr = path.read_bytes()
    assert ncgr[:4] == b"RGCN"
    assert ncgr[0x10:0x14] == b"RAHC"
    assert ncgr[0x1C] == 3
    assert ncgr[0x24] == 1

    height = int.from_bytes(ncgr[0x18:0x1A], "little") * 8
    width = int.from_bytes(ncgr[0x1A:0x1C], "little") * 8
    data_size = int.from_bytes(ncgr[0x14:0x18], "little") - 0x20
    encoded_data = bytearray(ncgr[0x30 : 0x30 + data_size])
    assert width * height == data_size * 2

    # NitroGFX's reverse LCG decodes the image from the trailing seed word toward the front.
    seed = int.from_bytes(encoded_data[-2:], "little")
    for offset in range(len(encoded_data) - 2, -1, -2):
        value = int.from_bytes(encoded_data[offset : offset + 2], "little") ^ (seed & 0xFFFF)
        encoded_data[offset : offset + 2] = value.to_bytes(2, "little")
        seed = (seed * 1103515245 + 24691) & 0xFFFFFFFF

    pixels = bytes(pixel for value in encoded_data for pixel in (value & 0x0F, value >> 4))
    image = Image.frombytes("P", (width, height), pixels)
    image.info["transparency"] = 0
    return image


def decode_nclr_palette(
    path: Path, rgb555_conversion_method: Rgb555ConversionMethod
) -> ImagePalette:
    """Decode a 16-color RGB555 NCLR palette."""
    nclr = path.read_bytes()
    assert nclr[:4] == b"RLCN"
    assert nclr[0x10:0x14] == b"TTLP"
    assert int.from_bytes(nclr[0x20:0x24], "little") == 32
    assert int.from_bytes(nclr[0x24:0x28], "little") == 16

    colors = []
    for offset in range(0x28, 0x48, 2):
        color = int.from_bytes(nclr[offset : offset + 2], "little")
        rgb555 = (color & 0x1F, (color >> 5) & 0x1F, (color >> 10) & 0x1F)
        colors.extend(rgb555_to_rgb888(rgb555, rgb555_conversion_method))

    return ImagePalette(mode="RGB", palette=bytes(colors))


def decode_nsbtx_image(nsbtx: NSBTX, texture_index: int) -> Image.Image:
    """Decode one 4bpp NSBTX texture as an indexed Pillow image."""
    _, texture = nsbtx.textures[texture_index]
    indices = bytes(pixel for value in texture.data1 for pixel in (value & 0x0F, value >> 4))
    image = Image.frombytes("P", texture.size, indices)
    if texture.isColor0Transparent:
        image.info["transparency"] = 0
    return image


def decode_nsbtx_palette(
    nsbtx: NSBTX,
    palette_index: int,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> ImagePalette:
    """Decode one NSBTX RGB555 palette into a Pillow image palette."""
    _, palette = nsbtx.palettes[palette_index]
    colors = []
    for color in palette.colors:
        colors.extend(rgb555_to_rgb888((color.r, color.g, color.b), rgb555_conversion_method))
    return ImagePalette(mode="RGB", palette=bytes(colors))
