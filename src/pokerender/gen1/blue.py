"""Generation 1 Blue renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, Rgb555ConversionMethod, require_supported
from .._support import Support
from ..assets import AssetCategory, AssetFamily, SpriteRequest


def support_for(family: AssetFamily, category: AssetCategory) -> Support | None:
    """Return the support constraints for a family/category, or None if unsupported."""
    # Blue is not implemented yet: register it as providing no sprite at all.
    return None


@require_supported(support_for)
def render(
    request: SpriteRequest,
    pokered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Blue sprite."""
    raise NotImplementedError
