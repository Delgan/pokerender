"""Registry of renderer implementations."""

from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from typing import assert_never

from . import gen1, gen2, gen3, gen4
from ._support import SupportSpec


class RendererGeneration(StrEnum):
    """Top-level renderer generations."""

    GEN1 = "gen1"
    GEN2 = "gen2"
    GEN3 = "gen3"
    GEN4 = "gen4"

    @property
    def ordinal(self) -> int:
        """Return the numeric generation used by asset catalogs."""
        return int(self.value.removeprefix("gen"))


class RendererSeries(StrEnum):
    """Renderer series within a generation."""

    CORE = "core"
    SIDE = "side"
    DEMO = "demo"


class RendererVersion(StrEnum):
    """Identifiers for game-version renderers."""

    RED_BLUE = "red-blue"
    RED_GREEN = "red-green"
    YELLOW = "yellow"
    STADIUM = "stadium"
    GOLD = "gold"
    SILVER = "silver"
    CRYSTAL = "crystal"
    FIRERED_LEAFGREEN = "firered-leafgreen"
    RUBY_SAPPHIRE = "ruby-sapphire"
    EMERALD = "emerald"
    GOLD_SILVER_SW97 = "gold-silver-sw97"
    GOLD_SW99 = "gold-sw99"
    SILVER_SW99 = "silver-sw99"
    HEARTGOLD_SOULSILVER = "heartgold-soulsilver"
    DIAMOND_PEARL = "diamond-pearl"
    PLATINUM = "platinum"


@dataclass(frozen=True, slots=True)
class RendererInfo:
    """Support specification and classification metadata for a version."""

    support_spec: SupportSpec
    generation: RendererGeneration
    series: RendererSeries


@cache
def get_renderer_info(version: RendererVersion) -> RendererInfo:
    """Return the renderer support specification and metadata for a version."""
    match version:
        case RendererVersion.RED_BLUE:
            return RendererInfo(
                gen1.core.red_blue.get_support_spec(),
                RendererGeneration.GEN1,
                RendererSeries.CORE,
            )
        case RendererVersion.RED_GREEN:
            return RendererInfo(
                gen1.core.red_green.get_support_spec(),
                RendererGeneration.GEN1,
                RendererSeries.CORE,
            )
        case RendererVersion.YELLOW:
            return RendererInfo(
                gen1.core.yellow.get_support_spec(),
                RendererGeneration.GEN1,
                RendererSeries.CORE,
            )
        case RendererVersion.STADIUM:
            return RendererInfo(
                gen1.side.stadium.get_support_spec(),
                RendererGeneration.GEN1,
                RendererSeries.SIDE,
            )
        case RendererVersion.GOLD:
            return RendererInfo(
                gen2.core.gold.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.CORE,
            )
        case RendererVersion.SILVER:
            return RendererInfo(
                gen2.core.silver.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.CORE,
            )
        case RendererVersion.CRYSTAL:
            return RendererInfo(
                gen2.core.crystal.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.CORE,
            )
        case RendererVersion.FIRERED_LEAFGREEN:
            return RendererInfo(
                gen3.core.firered_leafgreen.get_support_spec(),
                RendererGeneration.GEN3,
                RendererSeries.CORE,
            )
        case RendererVersion.RUBY_SAPPHIRE:
            return RendererInfo(
                gen3.core.ruby_sapphire.get_support_spec(),
                RendererGeneration.GEN3,
                RendererSeries.CORE,
            )
        case RendererVersion.EMERALD:
            return RendererInfo(
                gen3.core.emerald.get_support_spec(),
                RendererGeneration.GEN3,
                RendererSeries.CORE,
            )
        case RendererVersion.GOLD_SILVER_SW97:
            return RendererInfo(
                gen2.demo.gold_silver_sw97.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.DEMO,
            )
        case RendererVersion.GOLD_SW99:
            return RendererInfo(
                gen2.demo.gold_sw99.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.DEMO,
            )
        case RendererVersion.SILVER_SW99:
            return RendererInfo(
                gen2.demo.silver_sw99.get_support_spec(),
                RendererGeneration.GEN2,
                RendererSeries.DEMO,
            )
        case RendererVersion.HEARTGOLD_SOULSILVER:
            return RendererInfo(
                gen4.core.heartgold_soulsilver.get_support_spec(),
                RendererGeneration.GEN4,
                RendererSeries.CORE,
            )
        case RendererVersion.DIAMOND_PEARL:
            return RendererInfo(
                gen4.core.diamond_pearl.get_support_spec(),
                RendererGeneration.GEN4,
                RendererSeries.CORE,
            )
        case RendererVersion.PLATINUM:
            return RendererInfo(
                gen4.core.platinum.get_support_spec(),
                RendererGeneration.GEN4,
                RendererSeries.CORE,
            )
        case _:
            assert_never(version)
