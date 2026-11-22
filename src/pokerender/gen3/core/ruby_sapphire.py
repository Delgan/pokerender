"""Generation 3 Ruby/Sapphire renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_indexed_rgb555
from ..._image_ops import apply_indexed_patch, recolorize_image, shift_image_down
from ..._palette import get_image_palette, quantize_to_rgb555, read_jasc_palette
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    TrainerCategory,
    TrainerSprite,
)
from ._back_offset_resolver import resolve_back_sprite_offset_with_extra_steps


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    excluded_trainers = (
        # FRLG-exclusive trainers.
        "bill", "blue", "cool-couple", "crush-girl", "crush-kin", "daisy", "leaf", "mr-fuji",
        "painter", "red",
        # Emerald-exclusive Frontier brains.
        "anabel", "brandon", "greta", "lucy", "noland", "spenser", "tucker",
        # Emerald-exclusive gym leader.
        "juan",
    )  # fmt: skip

    pokemon_set = PokemonSet(gen=3, exclude=("deoxys-defense", "deoxys-attack", "deoxys-speed"))
    trainer_set = TrainerSet(gen=3, exclude=excluded_trainers)

    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokeruby: Path,
    *,
    japanese_variant: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Ruby/Sapphire sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeruby: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    pokemon = sprite.asset
    species_stem = pokemon.species.replace("-", "_")
    species_src = pokeruby / "graphics" / "pokemon" / species_stem

    match sprite.category:
        case PokemonCategory.FRONT_REGULAR:
            sprite_stem, palette_name = "front", "normal"
        case PokemonCategory.BACK_REGULAR:
            sprite_stem, palette_name = "back", "normal"
        case PokemonCategory.FRONT_SHINY:
            sprite_stem, palette_name = "front", "shiny"
        case PokemonCategory.BACK_SHINY:
            sprite_stem, palette_name = "back", "shiny"
        case PokemonCategory.ICON:
            raise ValueError("Unsupported category")

    match pokemon.species, pokemon.variant:
        case "unown", "exclamation" | "question":
            sprite_stem += f"_{pokemon.variant}_mark"
        case "unown", variant:
            sprite_stem += f"_{variant or 'a'}"
        case "castform", variant:
            variant = variant or "normal"
            palette_suffix = "_shiny" if palette_name == "shiny" else ""
            sprite_stem += f"_{variant}_form"
            palette_name = f"{variant}_form{palette_suffix}"

    source_path = species_src / f"{sprite_stem}.png"

    raw_palette = read_jasc_palette(species_src / f"{palette_name}.pal")
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    is_front = sprite.category in {PokemonCategory.FRONT_REGULAR, PokemonCategory.FRONT_SHINY}

    if pokemon.species == "spinda" and is_front:
        overlay_path = get_packaged_data() / "gen3-spinda-patches" / "ruby-sapphire.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    if not is_front:
        if pokemon.species == "unown" and pokemon.variant is not None and pokemon.variant != "a":
            suffix = {
                "exclamation": "EMARK",
                "question": "QMARK",
            }.get(pokemon.variant, pokemon.variant.upper())
            offset = resolve_back_sprite_offset_with_extra_steps(pokeruby, f"UNOWN_{suffix}")
        elif pokemon.species == "castform":
            offset = 0
        else:
            offset = resolve_back_sprite_offset_with_extra_steps(pokeruby, species_stem.upper())

        source = shift_image_down(source, offset, background=0)

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeruby: Path,
    *,
    japanese_variant: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    trainer = sprite.asset
    sprite_name = trainer.slug.replace("-", "_")

    if trainer.slug == "professor-birch":
        source_path = pokeruby / "graphics" / "birch_speech" / "birch.png"
    else:
        source_path = pokeruby / "graphics" / "trainers" / f"{sprite_name}.png"

    source = read_indexed_image(source_path)
    raw_palette = get_image_palette(source)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    # See: https://tcrf.net/Pok%C3%A9mon_Ruby_and_Sapphire/Version_Differences#Trainer_Sprites
    has_japanese_variant = {"cool-trainer-m", "hex-maniac", "psychic-f", "sailor"}

    if japanese_variant and trainer.slug in has_japanese_variant:
        # Unlike the Spinda patches, note that the images are 8-bit indexed PNG
        # with synthetic 16th value of the palette used to indicate transparency.
        patch_path = get_packaged_data() / "gen3-ruby-sapphire-japanese" / f"{trainer.slug}.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    if trainer.slug == "professor-birch":
        source.info["transparency"] = 0

    source = recolorize_image(source, new_palette)
    png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)
