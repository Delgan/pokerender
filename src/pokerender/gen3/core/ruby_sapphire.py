"""Generation 3 Ruby/Sapphire renderer."""

__all__ = ["get_support_spec", "render"]

from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from ... import _dispatch as dispatch
from ..._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    PokemonCategory,
    PokemonSprite,
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from .._palette import read_jasc_palette


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    # fmt: off
    excluded_trainers = (
        "anabel", "bill", "blue", "brandon", "cool-couple", "crush-girl", "crush-kin",
        "daisy", "greta", "juan", "leaf", "lucy", "mr-fuji", "noland", "painter", "red",
        "spenser", "tucker",
    )
    # fmt: on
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
    sprite: Sprite,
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
    category = sprite.category
    pokemon = sprite.asset
    species = pokemon.species.replace("-", "_")
    src = pokeruby / "graphics" / "pokemon" / species

    palette_name, template_name = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    if pokemon.species == "unown":
        variant = {
            "exclamation": "exclamation_mark",
            "question": "question_mark",
        }.get(pokemon.variant, pokemon.variant or "a")
        template_name = f"{template_name}_{variant}"
    elif pokemon.species == "castform":
        variant = pokemon.variant or "normal"
        template_name = f"{template_name}_{variant}_form"
        palette_suffix = "_shiny" if category.endswith("-shiny") else ""
        palette_name = f"{variant}_form{palette_suffix}"

    colors = read_jasc_palette(src / f"{palette_name}.pal")
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(src / f"{template_name}.png") as image:
        image.load()
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = files("pokerender").joinpath(
                "_data", "gen3-spinda-masks", "ruby-sapphire.png"
            )
            with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                image.paste(mask, mask=mask.convert("RGBA"))
        image.putpalette(palette)
        image.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeruby: Path,
    *,
    japanese_variant: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    sprite_name = sprite.asset.slug.replace("-", "_")
    if sprite.asset.slug == "professor-birch":
        source_path = pokeruby / "graphics" / "birch_speech" / "birch.png"
    else:
        source_path = pokeruby / "graphics" / "trainers" / f"{sprite_name}.png"

    output = BytesIO()
    with Image.open(source_path) as source:
        source.load()
        if japanese_variant:
            patch_path = files("pokerender").joinpath(
                "_data", "gen3-ruby-sapphire-japanese", f"{sprite.asset.slug}.png"
            )
            if patch_path.is_file():
                with patch_path.open("rb") as patch_file, Image.open(patch_file) as patch:
                    patch.load()
                    if patch.mode != "P" or patch.size != source.size:
                        raise ValueError(f"invalid Japanese trainer patch: {patch_path}")
                    # Patch index 0 is unchanged; index 16 clears a base pixel.
                    for y in range(source.height):
                        for x in range(source.width):
                            patch_index = patch.getpixel((x, y))
                            if not isinstance(patch_index, int):
                                raise ValueError(f"invalid Japanese trainer patch: {patch_path}")
                            if patch_index:
                                source.putpixel((x, y), 0 if patch_index == 16 else patch_index)
        source_palette = source.getpalette()
        if source_palette is None or len(source_palette) < 48:
            raise ValueError(f"trainer sprite has no 16-color palette: {source_path}")
        colors = tuple(
            (
                source_palette[index],
                source_palette[index + 1],
                source_palette[index + 2],
            )
            for index in range(0, 48, 3)
        )
        colors = tuple(
            rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
        )
        source.putpalette(
            ImagePalette.ImagePalette(
                "RGB", bytes(component for color in colors for component in color)
            )
        )
        if sprite.asset.slug == "professor-birch":
            source.info["transparency"] = 0
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
