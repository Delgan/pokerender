"""Shared image decoding helpers."""

from importlib.resources.abc import Traversable

from PIL import Image


def read_binary_image(path: Traversable) -> Image.Image:
    """Read a 1-bit image."""
    image = _read_image(path)
    assert image.mode == "1"
    return image


def read_grayscale_image(path: Traversable, *, bits: int) -> Image.Image:
    """Read a grayscale image with at most 2**bits distinct colors."""
    image = _read_image(path)
    assert image.mode == "L"
    # There is no way to check the bit depth of a grayscale image, because Pillow expands the values
    # to 8-bit on load. Therefore, we just verify the number of colors does not exceed expectations.
    assert image.getcolors(1 << bits) is not None
    return image


def read_indexed_image(path: Traversable, *, drop_transparency: bool = False) -> Image.Image:
    """Read an indexed image."""
    image = _read_image(path)
    if drop_transparency:
        # Some source assets have an useless fully opaque `tRNS` chunk.
        # Not all of them have it, though, e.g. Crystal Unown, hence the default `None` in `pop()`.
        image.info.pop("transparency", None)
    assert image.mode == "P"
    return image


def read_truecolor_image(path: Traversable) -> Image.Image:
    """Read an truecolor image."""
    image = _read_image(path)
    assert image.mode in {"RGB", "RGBA"}
    return image


def _read_image(path: Traversable) -> Image.Image:
    """Read and load an image from a path or packaged resource."""
    # Pillow documentations suggests to use a context manager, but it just adds indentation
    # without any benefits: the pixels data is not freed at exit, only the file handle is closed.
    # Therefore, it's fine to return the Image instance as is.
    # Note that we construct the Image from binary in order to stay compatible with Traversable API.
    with path.open("rb") as image_file, Image.open(image_file) as image:
        image.load()
    assert set(image.info) <= {"transparency"}
    return image
