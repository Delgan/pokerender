"""Generation 1 Red/Green renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod
from ..._rendering import RenderedSprite, require_supported
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)
from ._red_blue_green import render_pokemon, render_trainer


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=1)
    trainer_set = TrainerSet(gen=1, exclude=("jessie-and-james",))
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokegreen: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    added_transparency: bool = True,
    added_padding: bool = True,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
) -> RenderedSprite:
    """Render one Red/Green sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokegreen: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
    added_transparency: bool,
    added_padding: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    return render_pokemon(
        sprite,
        pokegreen,
        mask_set="red-green",
        palette_nth=2,
        rgb555_conversion_method=rgb555_conversion_method,
        added_transparency=added_transparency,
        added_padding=added_padding,
        gb_color_mode=gb_color_mode,
    )


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokegreen: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
    added_transparency: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    return render_trainer(
        sprite,
        pokegreen,
        mask_set="red-green",
        palette_nth=2,
        rgb555_conversion_method=rgb555_conversion_method,
        added_transparency=added_transparency,
        gb_color_mode=gb_color_mode,
    )
