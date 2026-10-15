"""Shared helpers for sprite renderers."""

from collections.abc import Callable
from enum import Enum, auto
from functools import wraps
from io import BytesIO
from pathlib import Path
from typing import Concatenate, assert_never

from PIL import Image
from PIL.Image import Image as PILImage
from PIL.PngImagePlugin import PngInfo

from ._errors import SpriteUnavailableError
from ._support import SupportSpec
from .assets import Sprite

type SupportedRenderer[S: Sprite, **P, R] = Callable[Concatenate[S, P], R]


def rgb888_to_rgb555(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Convert RGB888 channels to the 5-bit values used by GBA palettes."""
    return color[0] // 8, color[1] // 8, color[2] // 8


class Rgb555ConversionMethod(Enum):
    """Methods for expanding 5-bit RGB channels to 8 bits."""

    LEFT_SHIFT = auto()
    BIT_REPLICATION = auto()
    SCALE_TRUNCATE = auto()
    SCALE_ROUND = auto()


def rgb555_to_rgb888(
    color: tuple[int, int, int],
    method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> tuple[int, int, int]:
    """Convert RGB555 channels to RGB888 using the selected expansion method."""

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


def sbit_555() -> PngInfo:
    """Return PNG metadata declaring RGB555 palette precision."""
    info = PngInfo()
    info.add(b"sBIT", bytes((5, 5, 5)))
    return info


def sbit_5551() -> PngInfo:
    """Return PNG metadata declaring RGB555 precision and 1-bit alpha."""
    info = PngInfo()
    info.add(b"sBIT", bytes((5, 5, 5, 1)))
    return info


class RenderedSprite:
    """A rendered sprite stored as encoded PNG data."""

    __slots__ = ("_data",)

    def __init__(self, data: bytes) -> None:
        self._data = data

    @property
    def data(self) -> bytes:
        """Return the original encoded bytes."""
        return self._data

    def save_to(self, destination: Path) -> None:
        """Write the original bytes to the destination."""
        destination.write_bytes(self._data)

    def to_pil(self) -> PILImage:
        """Decode the bytes as a Pillow image without re-encoding them."""
        image = Image.open(BytesIO(self._data))
        image.load()
        return image


def require_supported[S: Sprite, **P, R](
    get_support_spec: Callable[[], SupportSpec[S]],
) -> Callable[[SupportedRenderer[S, P, R]], SupportedRenderer[Sprite, P, R]]:
    """Widen a renderer's sprite input with a typed availability check."""

    def decorator(render: SupportedRenderer[S, P, R]) -> SupportedRenderer[Sprite, P, R]:
        support_spec = get_support_spec()
        *_, gen, version = render.__module__.split(".")[-2:]
        version = version.replace("_", "-")

        @wraps(render)
        def wrapped(sprite: Sprite, *args: P.args, **kwargs: P.kwargs) -> R:
            if not support_spec.supports(sprite):
                raise SpriteUnavailableError(
                    f"sprite unavailable: "
                    f"{gen}/{version}/{sprite.family}/{sprite.category}/{sprite.asset.slug}"
                )
            return render(sprite, *args, **kwargs)

        return wrapped

    return decorator
