"""Generation 1 Yellow renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path as _Path
from typing import Never as _Never

from .. import _rendering, _support
from .. import assets as _assets


def get_support_spec() -> _support.SupportSpec[_Never]:
    """Return the renderer's sprite support specification."""
    return _support.SupportSpec()


@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.Sprite,
    pokeyellow: _Path,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
) -> _rendering.RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError
