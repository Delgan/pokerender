"""Shared helpers for sprite renderers."""

from collections.abc import Callable
from functools import wraps
from io import BytesIO
from pathlib import Path
from typing import Concatenate

from PIL import Image
from PIL.Image import Image as PILImage

from ._support import SupportSpec
from .assets import Sprite


class SpriteUnavailableError(ValueError):
    """The requested sprite is not present in the selected game version."""


type SupportedRenderer[S: Sprite, **P, R] = Callable[Concatenate[S, P], R]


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
