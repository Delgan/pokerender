"""Registry of renderer implementations."""

from enum import StrEnum
from typing import Protocol, assert_never

from . import gen1, gen2, gen3
from ._support import Support
from .assets import AssetCategory, AssetFamily


class Renderer(Protocol):
    """Interface implemented by each game-version renderer module."""

    def support_for(self, family: AssetFamily, category: AssetCategory) -> Support | None:
        """Return the support constraints for a family/category, or None if unsupported."""
        ...


class RendererVersion(StrEnum):
    """Identifiers for game-version renderers."""

    RED = "red"
    BLUE = "blue"
    YELLOW = "yellow"
    GOLD = "gold"
    SILVER = "silver"
    CRYSTAL = "crystal"
    FIRERED_LEAFGREEN = "firered-leafgreen"
    RUBY_SAPPHIRE = "ruby-sapphire"
    EMERALD = "emerald"


def get_renderer(version: RendererVersion) -> Renderer:
    """Return the renderer for a version."""
    match version:
        case RendererVersion.RED:
            return gen1.red
        case RendererVersion.BLUE:
            return gen1.blue
        case RendererVersion.YELLOW:
            return gen1.yellow
        case RendererVersion.GOLD:
            return gen2.gold
        case RendererVersion.SILVER:
            return gen2.silver
        case RendererVersion.CRYSTAL:
            return gen2.crystal
        case RendererVersion.FIRERED_LEAFGREEN:
            return gen3.firered_leafgreen
        case RendererVersion.RUBY_SAPPHIRE:
            return gen3.ruby_sapphire
        case RendererVersion.EMERALD:
            return gen3.emerald
        case _:
            assert_never(version)


def get_generation(version: RendererVersion) -> int:
    """Return the generation associated with a version."""
    match version:
        case RendererVersion.RED:
            return 1
        case RendererVersion.BLUE:
            return 1
        case RendererVersion.YELLOW:
            return 1
        case RendererVersion.GOLD:
            return 2
        case RendererVersion.SILVER:
            return 2
        case RendererVersion.CRYSTAL:
            return 2
        case RendererVersion.FIRERED_LEAFGREEN:
            return 3
        case RendererVersion.RUBY_SAPPHIRE:
            return 3
        case RendererVersion.EMERALD:
            return 3
        case _:
            assert_never(version)
