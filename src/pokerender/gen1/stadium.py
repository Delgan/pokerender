"""Generation 1 Stadium renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path
from typing import Never

from .._rendering import RenderedSprite, Rgb555ConversionMethod, require_supported
from .._support import SupportSpec
from ..assets import Sprite


def get_support_spec() -> SupportSpec[Never]:
    """Return the renderer's sprite support specification."""
    return SupportSpec()


@require_supported(get_support_spec)
def render(
    sprite: Sprite,
    pokestadium: Path,
    stadium_n64: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Stadium sprite."""
    raise NotImplementedError
