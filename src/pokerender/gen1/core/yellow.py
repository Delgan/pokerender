"""Generation 1 Yellow renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path
from typing import Never

from ..._color import Rgb555ConversionMethod
from ..._rendering import (
    RenderedSprite,
    require_supported,
)
from ..._support import SupportSpec
from ...assets import Sprite


def get_support_spec() -> SupportSpec[Never]:
    """Return the renderer's sprite support specification."""
    return SupportSpec()


@require_supported(get_support_spec)
def render(
    sprite: Sprite,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError
