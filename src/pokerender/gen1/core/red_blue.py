"""Generation 1 Red/Blue renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from PIL import Image

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_grayscale_image
from ..._image_encoding import encode_grayscale_l2
from ..._image_ops import (
    convert_grayscale_to_indexed,
    convert_indexed_to_grayscale,
    pad_image,
)
from ..._rendering import RenderedSprite, require_supported
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)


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
    pokered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    *,
    no_added_padding: bool = False,
) -> RenderedSprite:
    """Render one Red sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
    *,
    no_added_padding: bool,
) -> RenderedSprite:
    pokemon = sprite.asset

    aliases = {"mr-mime": "mr.mime", "nidoran-f": "nidoranf", "nidoran-m": "nidoranm"}
    species_stem = aliases.get(pokemon.species, pokemon.species)

    is_back = sprite.category is PokemonCategory.BACK_REGULAR

    if is_back:
        source_path = pokered / "gfx" / "pokemon" / "back" / f"{species_stem}b.png"
    else:
        source_path = pokered / "gfx" / "pokemon" / "front" / f"{species_stem}.png"

    source = read_grayscale_image(source_path, bits=2)
    source = convert_grayscale_to_indexed(source, mapping=[3, 2, 1, 0])

    if is_back:
        # See "scale_sprites.asm".
        source = source.resize((64, 64), resample=Image.Resampling.NEAREST)
        source = source.crop((0, 0, 56, 56))
    elif not no_added_padding:
        offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
        source = pad_image(source, size=(56, 56), offset=offset, background=0)

    source = convert_indexed_to_grayscale(source, mapping=[3, 2, 1, 0])

    png_bytes = encode_grayscale_l2(source, bits=2)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokered: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "bird-keeper": "birdkeeper",
        "blue": "rival1",
        "black-belt": "blackbelt",
        "blue-champion": "rival3",
        "blue-early": "rival1",
        "blue-late": "rival2",
        "bug-catcher": "bugcatcher",
        "camper": "jr.trainerm",
        "cool-trainer-f": "cooltrainerf",
        "cool-trainer-m": "cooltrainerm",
        "cue-ball": "cueball",
        "fisherman": "fisher",
        "lt-surge": "lt.surge",
        "picnicker": "jr.trainerf",
        "professor-oak": "prof.oak",
        "psychic-m": "psychic",
        "rocket-grunt-m": "rocket",
        "super-nerd": "supernerd",
        "swimmer-m": "swimmer",
    }
    if sprite.asset.slug == "red":
        source_path = pokered / "gfx" / "player" / "red.png"
    else:
        sprite_stem = aliases.get(sprite.asset.slug, sprite.asset.slug)
        source_path = pokered / "gfx" / "trainers" / f"{sprite_stem}.png"

    source = read_grayscale_image(source_path, bits=2)
    png_bytes = encode_grayscale_l2(source, bits=2)

    return RenderedSprite(png_bytes)
