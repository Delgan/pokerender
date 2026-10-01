"""Generation 1 Yellow renderer."""

from pathlib import Path

from .._rendering import RenderedSprite, Rgb555ConversionMethod, require_supported
from ..assets import AssetFamily, PokemonCategory, SpriteRequest


def families() -> tuple[AssetFamily, ...]:
    """Return the asset families supported by Yellow."""
    return (AssetFamily.POKEMON,)


def categories(family: AssetFamily) -> tuple[PokemonCategory, ...]:
    """Return the categories supported by Yellow for a family."""
    if family is AssetFamily.POKEMON:
        return (PokemonCategory.FRONT_REGULAR, PokemonCategory.BACK_REGULAR)
    return ()


def supports(request: SpriteRequest) -> bool:
    """Return whether Yellow contains the requested sprite."""
    return request.asset.generation <= 1 and request.category in categories(request.family)


@require_supported(supports)
def render(
    request: SpriteRequest,
    pokeyellow: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Yellow sprite."""
    raise NotImplementedError
