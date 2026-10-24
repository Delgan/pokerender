"""Generation 3 FireRed/LeafGreen renderer."""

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
from ..._support import ItemSet, PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import (
    ItemCategory,
    ItemSprite,
    PokemonCategory,
    PokemonSprite,
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from .._item_icons import item_icon_paths
from .._palette import read_jasc_palette


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite | ItemSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=3, exclude=("deoxys-speed",))
    trainer_set = TrainerSet(
        gen=1,
        exclude=("jessie-and-james",),
        include=(
            "aroma-lady",
            "bill",
            "brendan",
            "cool-couple",
            "crush-girl",
            "crush-kin",
            "daisy",
            "lady",
            "leaf",
            "may",
            "mr-fuji",
            "painter",
            "pokemon-breeder-f",
            "pokemon-ranger-f",
            "pokemon-ranger-m",
            "psychic-f",
            "red",
            "rocket-grunt-f",
            "ruin-maniac",
            "sis-and-bro",
            "swimmer-f",
            "tuber-f",
            "twins",
            "young-couple",
        ),
    )
    item_set = ItemSet(gen=3, exclude=("magma-emblem", "old-sea-map"))
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
        Support(ItemCategory.ICON, item_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: Sprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one FireRed/LeafGreen sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    category = sprite.category
    pokemon = sprite.asset
    species = pokemon.species.replace("-", "_")
    src = pokefirered / "graphics" / "pokemon" / species
    palette_src = src
    template_src = src

    if pokemon.species == "unown":
        variant = {
            "exclamation": "exclamation_mark",
            "question": "question_mark",
        }.get(pokemon.variant, pokemon.variant or "a")
        template_src /= variant
    elif pokemon.species == "castform":
        variant_src = src / (pokemon.variant or "normal")
        palette_src = variant_src
        template_src = variant_src

    palette_name, template_name = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    deoxys_crop_top = True
    if pokemon.species == "deoxys":
        if pokemon.slug == "deoxys-defense":
            template_name += "_def"
            deoxys_crop_top = False
        elif pokemon.slug == "deoxys-attack":
            deoxys_crop_top = False

    colors = read_jasc_palette(palette_src / f"{palette_name}.pal")
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(template_src / f"{template_name}.png") as source:
        source.load()
        if pokemon.species == "deoxys":
            height = source.height // 2
            top = 0 if deoxys_crop_top else height
            with source.crop((0, top, source.width, top + height)) as image:
                image.putpalette(palette)
                image.save(
                    output,
                    format="PNG",
                    bits=4,
                    pnginfo=sbit_555(),
                    compress_level=9,
                )
        else:
            if pokemon.species == "spinda" and category.startswith("front-"):
                spots_pattern = files("pokerender").joinpath(
                    "_data", "gen3-spinda-masks", "firered-leafgreen.png"
                )
                with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                    source.paste(mask, mask=mask.convert("RGBA"))
            source.putpalette(palette)
            source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    trainer_slug = sprite.asset.slug
    trainer_aliases = {
        "agatha": "elite_four_agatha",
        "blaine": "leader_blaine",
        "blue": "rival_early",
        "blue-champion": "champion_rival",
        "blue-early": "rival_early",
        "blue-late": "rival_late",
        "brock": "leader_brock",
        "bruno": "elite_four_bruno",
        "erika": "leader_erika",
        "gambler": "gamer",
        "giovanni": "leader_giovanni",
        "koga": "leader_koga",
        "lance": "elite_four_lance",
        "lorelei": "elite_four_lorelei",
        "lt-surge": "leader_lt_surge",
        "misty": "leader_misty",
        "pokemon-breeder-f": "pokemon_breeder",
        "sabrina": "leader_sabrina",
    }
    sprite_name = trainer_aliases.get(trainer_slug, trainer_slug.replace("-", "_"))
    if sprite_name in {"brendan", "may"}:
        sprite_name = f"ruby_sapphire_{sprite_name}"
    if trainer_slug in {"bill", "daisy", "mr-fuji"}:
        # Fame Checker portraits embed their palettes and are stored outside front_pics.
        source_path = (
            pokefirered / "graphics" / "fame_checker" / f"{trainer_slug.replace('-', '_')}.png"
        )
        with Image.open(source_path) as source:
            source_palette = source.getpalette()
        if source_palette is None or len(source_palette) < 48:
            raise ValueError(f"expected a 16-colour palette: {source_path}")
        colors = tuple(
            (source_palette[index], source_palette[index + 1], source_palette[index + 2])
            for index in range(0, 48, 3)
        )
    else:
        source_path = (
            pokefirered / "graphics" / "trainers" / "front_pics" / f"{sprite_name}_front_pic.png"
        )
        palette_path = pokefirered / "graphics" / "trainers" / "palettes" / f"{sprite_name}.pal"
        colors = read_jasc_palette(palette_path)
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(source_path) as source:
        source.load()
        source.putpalette(palette)
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: ItemSprite,
    pokefirered: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    # Catalog slugs differ from FireRed/LeafGreen item IDs for these legacy names.
    aliases = {
        "auroraticket": "AURORA_TICKET",
        "dowsing-machine": "ITEMFINDER",
        "mysticticket": "MYSTIC_TICKET",
        "parcel": "OAKS_PARCEL",
        "rm-1-key": "ROOM_1_KEY",
        "rm-2-key": "ROOM_2_KEY",
        "rm-4-key": "ROOM_4_KEY",
        "rm-6-key": "ROOM_6_KEY",
        "x-defense": "X_DEFEND",
        "x-sp-atk": "X_SPECIAL",
    }
    stem = sprite.asset.slug.replace("-", "_")
    item_id = aliases.get(sprite.asset.slug, stem.upper())
    icon_path, palette_path = item_icon_paths(pokefirered, item_id)
    colors = read_jasc_palette(palette_path)
    if len(colors) != 16:
        raise ValueError(f"expected 16 palette entries, got {len(colors)}")

    colors = tuple(
        rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
    )
    palette = ImagePalette.ImagePalette(
        "RGB", bytes(component for color in colors for component in color)
    )

    output = BytesIO()
    with Image.open(icon_path) as source:
        source.load()
        source.putpalette(palette)
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
