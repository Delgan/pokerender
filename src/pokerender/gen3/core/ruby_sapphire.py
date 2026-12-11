"""Generation 3 Ruby/Sapphire renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_animated_indexed_rgb555, encode_indexed_rgb555
from ..._image_ops import (
    apply_indexed_patch,
    recolorize_image,
    shift_image_down,
    split_vstacked_frames,
)
from ..._palette import get_image_palette, quantize_to_rgb555, read_jasc_palette
from ..._regions import Region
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
from ._pokemon_icons_resolver import (
    format_pokemon_icon_comment_key,
    resolve_pokemon_icon_palette_path_by_comment,
)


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

    excluded_deoxys = ("deoxys-defense", "deoxys-attack", "deoxys-speed")
    excluded_castform = ("castform-rainy", "castform-snowy", "castform-sunny")
    pokemon_set = PokemonSet(gen=3, exclude=excluded_deoxys)
    pokemon_icon_set = PokemonSet(gen=3, exclude=(*excluded_deoxys, *excluded_castform))
    trainer_set = TrainerSet(gen=3, exclude=excluded_trainers)

    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(PokemonCategory.ICON, pokemon_icon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokeruby: Path,
    *,
    region: Region = Region.INTERNATIONAL,
    animated: bool = True,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Ruby/Sapphire sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeruby: Path,
    *,
    animated: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    assert sprite.category not in (
        PokemonCategory.FOLLOWER_NORTH_REGULAR,
        PokemonCategory.FOLLOWER_WEST_REGULAR,
        PokemonCategory.FOLLOWER_EAST_REGULAR,
        PokemonCategory.FOLLOWER_SOUTH_REGULAR,
        PokemonCategory.FOLLOWER_NORTH_SHINY,
        PokemonCategory.FOLLOWER_WEST_SHINY,
        PokemonCategory.FOLLOWER_EAST_SHINY,
        PokemonCategory.FOLLOWER_SOUTH_SHINY,
    )

    pokemon = sprite.asset
    species_stem = pokemon.species.replace("-", "_")
    species_src = pokeruby / "graphics" / "pokemon" / species_stem

    match sprite.category:
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.FRONT_SHINY:
            sprite_stem = "front"
        case PokemonCategory.BACK_REGULAR | PokemonCategory.BACK_SHINY:
            sprite_stem = "back"
        case PokemonCategory.ICON:
            sprite_stem = "icon"

    match sprite.category:
        case PokemonCategory.FRONT_SHINY | PokemonCategory.BACK_SHINY:
            palette_path = species_src / "shiny.pal"
        case PokemonCategory.FRONT_REGULAR | PokemonCategory.BACK_REGULAR:
            palette_path = species_src / "normal.pal"
        case PokemonCategory.ICON:
            comment_name = format_pokemon_icon_comment_key(pokemon.species, pokemon.variant)
            palette_path = resolve_pokemon_icon_palette_path_by_comment(pokeruby, comment_name)

    if pokemon.species == "unown":
        variant = pokemon.variant or "a"
        mark_suffix = "_mark" if variant in {"exclamation", "question"} else ""
        sprite_stem += f"_{variant}{mark_suffix}"
    elif pokemon.species == "castform" and sprite.category is not PokemonCategory.ICON:
        variant = pokemon.variant or "normal"
        sprite_stem += f"_{variant}_form"
        palette_suffix = "_shiny" if sprite.category.is_shiny() else ""
        palette_path = species_src / f"{variant}_form{palette_suffix}.pal"

    source_path = species_src / f"{sprite_stem}.png"

    raw_palette = read_jasc_palette(palette_path)
    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    source = read_indexed_image(source_path)

    if sprite.category.is_front() and pokemon.species == "spinda":
        overlay_path = get_packaged_data() / "gen3-spinda-patches" / "ruby-sapphire.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    if sprite.category.is_back():
        if pokemon.species == "unown" and pokemon.variant not in ("a", None):
            remap = {"exclamation": "EMARK", "question": "QMARK"}
            suffix = remap.get(pokemon.variant, pokemon.variant.upper())
            offset = resolve_back_sprite_offset_with_extra_steps(pokeruby, f"UNOWN_{suffix}")
        elif pokemon.species == "castform":
            offset = 0
        else:
            offset = resolve_back_sprite_offset_with_extra_steps(pokeruby, species_stem.upper())

        source = shift_image_down(source, offset, background=0)

    source = recolorize_image(source, new_palette)

    if sprite.category is PokemonCategory.ICON:
        top, bottom = split_vstacked_frames(source)

        if animated:
            png_bytes = encode_animated_indexed_rgb555([top, bottom], [(10, 60), (10, 60)], bits=4)
        else:
            png_bytes = encode_indexed_rgb555(top, bits=4)
    else:
        png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeruby: Path,
    *,
    region: Region,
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

    if region is Region.JAPANESE and trainer.slug in has_japanese_variant:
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
