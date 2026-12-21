"""Shared image operations."""

from collections.abc import Sequence

from PIL import Image as PILImage
from PIL.Image import Image
from PIL.ImagePalette import ImagePalette


def recolorize_image(image: Image, palette: ImagePalette) -> Image:
    """Return a copy of an indexed image with a replacement palette."""
    assert image.mode == "P"
    result = image.copy()
    result.putpalette(palette)
    return result


def apply_indexed_patch(source: Image, patch: Image) -> Image:
    """Return a copy of an indexed image with a patch applied."""
    assert source.mode == "P"
    assert patch.mode == "P"
    assert source.size == patch.size
    result = source.copy()
    mask = patch.convert("RGBA").getchannel("A")
    result.paste(patch, mask=mask)
    return result


def apply_transparency_mask(source: Image, mask: Image, *, transparency_index: int) -> Image:
    """Return a copy with masked pixels set to transparent."""
    assert source.mode == "P"
    assert mask.mode == "1"
    assert source.size == mask.size
    result = source.copy()
    result.paste(transparency_index, mask=mask)
    result.info["transparency"] = transparency_index
    return result


def pad_image(
    image: Image, size: tuple[int, int], offset: tuple[int, int], background: int
) -> Image:
    """Return an indexed image padded onto a new canvas."""
    assert image.mode == "P"
    canvas = PILImage.new("P", size, background)
    if image.palette is not None:
        canvas.putpalette(image.palette)
    canvas.info.update(image.info)
    canvas.paste(image, offset)
    return canvas


def shift_image_down(image: Image, offset: int, background: int) -> Image:
    """Return an indexed image shifted down on a same-size canvas."""
    assert offset >= 0
    return pad_image(image, size=image.size, offset=(0, offset), background=background)


def shift_image_up(image: Image, offset: int, background: int) -> Image:
    """Return an indexed image shifted up on a same-size canvas."""
    assert offset >= 0
    return pad_image(image, size=image.size, offset=(0, -offset), background=background)


def resize_and_crop_image(
    image: Image, size: tuple[int, int], box: tuple[int, int, int, int]
) -> Image:
    """Resize an image with nearest-neighbor sampling, then crop to the given box."""
    return image.resize(size, resample=PILImage.Resampling.NEAREST).crop(box)


def split_vstacked_frames(image: Image) -> list[Image]:
    """Split a vertically stacked image into square frames."""
    width, height = image.size
    assert height % width == 0
    num_frames = height // width
    return [image.crop((0, i * width, width, (i + 1) * width)) for i in range(num_frames)]


def split_hstacked_frames(image: Image) -> list[Image]:
    """Split a horizontally stacked image into square frames."""
    width, height = image.size
    assert width % height == 0
    num_frames = width // height
    return [image.crop((i * height, 0, (i + 1) * height, height)) for i in range(num_frames)]


def convert_grayscale_to_indexed(image: Image, *, mapping: Sequence[int]) -> Image:
    """Return an indexed image with indices mapped from grayscale levels (palette is left unset)."""
    assert image.mode == "L"
    num_levels = len(mapping)
    assert num_levels in {2**2, 2**4, 2**8}
    assert set(mapping) == set(range(num_levels))
    scale = 255 // (num_levels - 1)
    scaled_values = [level * scale for level in range(num_levels)]
    assert set(image.get_flattened_data()) <= set(scaled_values)
    lut = [0] * 256
    for grayscale, index in zip(scaled_values, mapping, strict=True):
        lut[grayscale] = index
    return image.point(lut, mode="P")


def convert_indexed_to_grayscale(image: Image, *, mapping: Sequence[int]) -> Image:
    """Return a grayscale image with levels mapped from indices (palette is ignored)."""
    assert image.mode == "P"
    num_levels = len(mapping)
    assert num_levels in {2**2, 2**4, 2**8}
    assert set(mapping) == set(range(num_levels))
    scale = 255 // (num_levels - 1)
    scaled_values = [level * scale for level in range(num_levels)]
    assert set(image.get_flattened_data()) <= set(mapping)
    lut = [0] * 256
    for grayscale, index in zip(scaled_values, mapping, strict=True):
        lut[index] = grayscale
    return image.point(lut, mode="L")


def convert_indexed_to_grayscale_transparency(image: Image, *, mapping: Sequence[int]) -> Image:
    """Return a transparent grayscale image with levels mapped from indices (palette is ignored)."""
    assert image.mode == "P"
    assert "transparency" in image.info
    num_levels = len(mapping)
    assert num_levels in {2**2, 2**4}
    assert set(mapping) == set(range(num_levels))
    scale = 255 // (num_levels - 1)
    scaled_values = [level * scale for level in range(num_levels)]
    transparency_index = image.info["transparency"]
    assert set(image.get_flattened_data()) <= set(mapping) | {transparency_index}
    lut = [0] * 256
    for grayscale, index in zip(scaled_values, mapping, strict=True):
        lut[index] = grayscale
    lut[transparency_index] = 255 - 255 // (num_levels**2 - 1)
    result = image.point(lut, mode="L")
    # We use the unused sample just below white, because it matches all image backgrounds so far.
    # This could become a parameter, though.
    near_white = num_levels**2 - 2
    # tRNS stores the raw N-bit sample, while L-mode pixels use 8-bit-expanded values.
    result.info["transparency"] = near_white
    return result
