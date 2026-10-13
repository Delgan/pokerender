"""Registry of renderer implementations."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, assert_never

from . import gen1, gen2, gen3, proto
from ._support import SupportSpec


class Renderer(Protocol):
    """Interface implemented by each game-version renderer module."""

    def get_support_spec(self) -> SupportSpec:
        """Return the renderer's sprite-support specification."""
        ...


class RendererGeneration(StrEnum):
    """Top-level renderer generations, including the prototype collection."""

    GEN1 = "gen1"
    GEN2 = "gen2"
    GEN3 = "gen3"
    PROTO = "proto"


class RendererVersion(StrEnum):
    """Identifiers for game-version renderers."""

    RED = "red"
    BLUE = "blue"
    YELLOW = "yellow"
    STADIUM = "stadium"
    GOLD = "gold"
    SILVER = "silver"
    CRYSTAL = "crystal"
    FIRERED_LEAFGREEN = "firered-leafgreen"
    RUBY_SAPPHIRE = "ruby-sapphire"
    EMERALD = "emerald"
    GOLD_SILVER_SW97 = "gold-silver-sw97"


@dataclass(frozen=True, slots=True)
class RendererInfo:
    """Renderer implementation and generation metadata for a version."""

    renderer: Renderer
    generation: RendererGeneration
    pokedex_generation: int


def get_renderer_info(version: RendererVersion) -> RendererInfo:
    """Return the renderer implementation and metadata for a version."""
    match version:
        case RendererVersion.RED:
            return RendererInfo(gen1.red, RendererGeneration.GEN1, 1)
        case RendererVersion.BLUE:
            return RendererInfo(gen1.blue, RendererGeneration.GEN1, 1)
        case RendererVersion.YELLOW:
            return RendererInfo(gen1.yellow, RendererGeneration.GEN1, 1)
        case RendererVersion.STADIUM:
            return RendererInfo(gen1.stadium, RendererGeneration.GEN1, 1)
        case RendererVersion.GOLD:
            return RendererInfo(gen2.gold, RendererGeneration.GEN2, 2)
        case RendererVersion.SILVER:
            return RendererInfo(gen2.silver, RendererGeneration.GEN2, 2)
        case RendererVersion.CRYSTAL:
            return RendererInfo(gen2.crystal, RendererGeneration.GEN2, 2)
        case RendererVersion.FIRERED_LEAFGREEN:
            return RendererInfo(gen3.firered_leafgreen, RendererGeneration.GEN3, 3)
        case RendererVersion.RUBY_SAPPHIRE:
            return RendererInfo(gen3.ruby_sapphire, RendererGeneration.GEN3, 3)
        case RendererVersion.EMERALD:
            return RendererInfo(gen3.emerald, RendererGeneration.GEN3, 3)
        case RendererVersion.GOLD_SILVER_SW97:
            return RendererInfo(proto.gold_silver_sw97, RendererGeneration.PROTO, 2)
        case _:
            assert_never(version)
