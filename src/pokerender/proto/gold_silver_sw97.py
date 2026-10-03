"""Support specification for the 1997 Gold and Silver Spaceworld prototype."""

from pathlib import Path

from .._rendering import RenderedSprite, require_supported
from .._support import support_spec_from_matcher
from ..assets import AssetCategory, AssetFamily, SpriteRequest


@support_spec_from_matcher
def get_support_spec(family: AssetFamily, category: AssetCategory) -> None:
    """Return no support until Spaceworld sprite rendering is implemented."""
    return


@require_supported(get_support_spec)
def render(request: SpriteRequest, pokegold_spaceworld: Path) -> RenderedSprite:
    """Render one Spaceworld sprite (not implemented yet)."""
    raise NotImplementedError("Spaceworld 1997 sprite rendering is not implemented yet")
