"""Shared helpers for sprite renderers."""

from collections.abc import Callable
from functools import wraps
from io import BytesIO
from pathlib import Path
from typing import Any, TypeVar

from PIL import Image
from PIL.Image import Image as PILImage

from ._errors import SpriteUnavailableError
from .catalog import Pokemon

R = TypeVar("R")


def rgb888_to_rgb555(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Convert RGB888 channels to the 5-bit values used by GBA palettes."""
    return color[0] // 8, color[1] // 8, color[2] // 8


def rgb555_to_rgb888(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Convert GBA RGB555 channels using gbagfx's upconversion algorithm."""
    return (
        color[0] * 255 // 31,
        color[1] * 255 // 31,
        color[2] * 255 // 31,
    )


def gbc_rgb555_to_rgb888(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Convert Game Boy Color RGB555 channels to RGB888."""
    return (
        (color[0] << 3) | (color[0] >> 2),
        (color[1] << 3) | (color[1] >> 2),
        (color[2] << 3) | (color[2] >> 2),
    )


class RenderedSprite:
    """Encoded sprite data and the file suffix it should be written with."""

    __slots__ = ("_data", "_suffix")

    def __init__(self, data: bytes, suffix: str) -> None:
        if not suffix.startswith(".") or "/" in suffix or "\\" in suffix:
            raise ValueError(f"invalid sprite suffix: {suffix!r}")
        self._data = bytes(data)
        self._suffix = suffix

    @property
    def data(self) -> bytes:
        """Return the original encoded bytes."""
        return self._data

    @property
    def suffix(self) -> str:
        """Return the file suffix, including the leading dot."""
        return self._suffix

    def save(self, destination: Path, *, with_suffix: bool = True) -> Path:
        """Write the original bytes and return the path that was written."""
        destination = Path(destination)
        if with_suffix:
            destination = destination.with_suffix(self._suffix)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self._data)
        return destination

    def to_pil(self) -> PILImage:
        """Decode the bytes as a Pillow image without re-encoding them."""
        image = Image.open(BytesIO(self._data))
        image.load()
        return image


def require_supported(supports: Callable[[str, Pokemon], bool]):
    """Decorate a renderer with its version-specific availability check."""

    def decorator(render: Callable[..., R]):
        *_, gen, version = render.__module__.split(".")[-2:]
        version = version.replace("_", "-")

        @wraps(render)
        def wrapped(category: str, pokemon: Pokemon, *args: Path, **kwargs: Any) -> R:
            if not supports(category, pokemon):
                raise SpriteUnavailableError(
                    f"sprite unavailable: {gen}/{version}/{category}/{pokemon.slug}"
                )
            return render(category, pokemon, *args, **kwargs)

        return wrapped

    return decorator
