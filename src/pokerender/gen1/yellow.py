"""Generation 1 Yellow renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, Rgb555ConversionMethod, require_supported
from .._support import Support, support_spec_from_matcher
from ..assets import PokemonSprite, Sprite, SpriteCategory, TrainerSprite


@support_spec_from_matcher((PokemonSprite, TrainerSprite))
def get_support_spec(category: SpriteCategory) -> Support | None:
    """Return the support constraints for a category, or None if unsupported."""
    # Yellow is not implemented yet: register it as providing no sprite at all.
    return None


@require_supported(get_support_spec)
def render(
    sprite: Sprite,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError
