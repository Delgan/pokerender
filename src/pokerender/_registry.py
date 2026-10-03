"""Registry of renderer implementations."""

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
    GOLD = "gold"
    SILVER = "silver"
    CRYSTAL = "crystal"
    FIRERED_LEAFGREEN = "firered-leafgreen"
    RUBY_SAPPHIRE = "ruby-sapphire"
    EMERALD = "emerald"
    GOLD_SILVER_SW97 = "gold-silver-sw97"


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
        case RendererVersion.GOLD_SILVER_SW97:
            return proto.gold_silver_sw97
        case _:
            assert_never(version)


def get_generation(version: RendererVersion) -> RendererGeneration:
    """Return the renderer generation associated with a version."""
    match version:
        case RendererVersion.RED:
            return RendererGeneration.GEN1
        case RendererVersion.BLUE:
            return RendererGeneration.GEN1
        case RendererVersion.YELLOW:
            return RendererGeneration.GEN1
        case RendererVersion.GOLD:
            return RendererGeneration.GEN2
        case RendererVersion.SILVER:
            return RendererGeneration.GEN2
        case RendererVersion.CRYSTAL:
            return RendererGeneration.GEN2
        case RendererVersion.FIRERED_LEAFGREEN:
            return RendererGeneration.GEN3
        case RendererVersion.RUBY_SAPPHIRE:
            return RendererGeneration.GEN3
        case RendererVersion.EMERALD:
            return RendererGeneration.GEN3
        case RendererVersion.GOLD_SILVER_SW97:
            return RendererGeneration.PROTO
        case _:
            assert_never(version)


def get_pokedex_generation(version: RendererVersion) -> int:
    """Return the Pokédex generation associated with a renderer version."""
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
        case RendererVersion.GOLD_SILVER_SW97:
            return 2
        case _:
            assert_never(version)
