"""Generation 1 Yellow renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path as _Path

from .. import _rendering, _support
from .. import assets as _assets


@_support.support_spec_from_matcher((_assets.PokemonSprite, _assets.TrainerSprite))
def get_support_spec(category: _assets.SpriteCategory) -> _support.Support | None:
    """Return the support constraints for a category, or None if unsupported."""
    # Yellow is not implemented yet: register it as providing no sprite at all.
    return None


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
