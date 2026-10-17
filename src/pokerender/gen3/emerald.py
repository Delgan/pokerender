"""Generation 3 Emerald renderer."""

__all__ = ["get_support_spec", "render"]

import re
from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from .. import _dispatch as dispatch
from .._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from .._support import CatalogFilter, ItemSupport, PokemonSupport, SupportSpec, TrainerSupport
from ..assets import (
    ItemCategory,
    ItemSprite,
    PokemonCategory,
    PokemonSprite,
    Sprite,
    TrainerCategory,
    TrainerSprite,
)
from ._palette import read_jasc_palette


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite | ItemSprite]:
    """Return the renderer's sprite support specification."""
    return SupportSpec(
        PokemonSupport(
            filter=CatalogFilter(max_gen=3, exclude=("deoxys-defense", "deoxys-attack")),
            categories=(
                PokemonCategory.FRONT_REGULAR,
                PokemonCategory.BACK_REGULAR,
                PokemonCategory.FRONT_SHINY,
                PokemonCategory.BACK_SHINY,
            ),
        ),
        TrainerSupport(
            filter=CatalogFilter(
                min_gen=3, max_gen=3, version="rse", exclude=("magma-admin-f", "leader-wallace")
            ),
            categories=(TrainerCategory.FRONT,),
        ),
        ItemSupport(filter=CatalogFilter(max_gen=3), categories=(ItemCategory.ICON,)),
    )


def _item_icon_paths(pokeemerald: Path) -> dict[str, tuple[Path, Path]]:
    """Read Emerald's item-to-icon and icon-to-file tables."""
    table = (pokeemerald / "src" / "data" / "item_icon_table.h").read_text(encoding="ascii")
    graphics = (pokeemerald / "src" / "data" / "graphics" / "items.h").read_text(encoding="ascii")
    graphics_path_pattern: re.Pattern[str] = re.compile(
        r"const u32 (gItemIcon(?:Palette)?_[A-Za-z0-9_]+)\[\] = "
        r'INCGFX_U32\("([^"]+)"'
    )
    graphics_paths = {
        match.group(1): match.group(2) for match in graphics_path_pattern.finditer(graphics)
    }
    item_table_pattern: re.Pattern[str] = re.compile(
        r"\[ITEM_([A-Za-z0-9_]+)\]\s*=\s*"
        r"\{\s*(gItemIcon_[A-Za-z0-9_]+),\s*"
        r"(gItemIconPalette_[A-Za-z0-9_]+)\s*\}"
    )
    icon_paths: dict[str, tuple[Path, Path]] = {}
    for match in item_table_pattern.finditer(table):
        item_id, icon, palette = match.groups()
        icon_paths[item_id] = (
            pokeemerald / graphics_paths[icon],
            pokeemerald / graphics_paths[palette],
        )
    return icon_paths


@dispatch.declare
@require_supported(get_support_spec)
def render(
    sprite: Sprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Emerald sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    category = sprite.category
    pokemon = sprite.asset
    species = pokemon.species.replace("-", "_")
    src = pokeemerald / "graphics" / "pokemon" / species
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

    palette_name, view = {
        "front-regular": ("normal", "front"),
        "back-regular": ("normal", "back"),
        "front-shiny": ("shiny", "front"),
        "back-shiny": ("shiny", "back"),
    }[category]

    template_name = "anim_front" if view == "front" else "back"
    if pokemon.species == "deoxys" and pokemon.variant == "speed":
        crop_top = False
    else:
        crop_top = True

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
        if pokemon.species == "spinda" and category.startswith("front-"):
            spots_pattern = files("pokerender").joinpath(
                "_data", "gen3-spinda-masks", "emerald.png"
            )
            with spots_pattern.open("rb") as mask_file, Image.open(mask_file) as mask:
                source.paste(mask, mask=mask.convert("RGBA"))
        source.putpalette(palette)
        if source.height > 64:
            height = source.height // 2
            top = 0 if crop_top else height
            with source.crop((0, top, source.width, top + height)) as image:
                image.save(
                    output,
                    format="PNG",
                    bits=4,
                    pnginfo=sbit_555(),
                    compress_level=9,
                )
        else:
            source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    sprite_name = sprite.asset.slug.replace("cool-trainer-", "cooltrainer-").replace("-", "_")
    if sprite_name == "magma_admin_m":
        sprite_name = "magma_admin"
    elif sprite_name == "champion_steven":
        sprite_name = "steven"
    source_path = pokeemerald / "graphics" / "trainers" / "front_pics" / f"{sprite_name}.png"
    palette_path = pokeemerald / "graphics" / "trainers" / "palettes" / f"{sprite_name}.pal"

    output = BytesIO()
    with Image.open(source_path) as source:
        source.load()
        if palette_path.is_file():
            colors = read_jasc_palette(palette_path)
        else:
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

        if len(colors) != 16:
            raise ValueError(f"expected 16 palette entries, got {len(colors)}")
        colors = tuple(
            rgb555_to_rgb888(rgb888_to_rgb555(color), rgb555_conversion_method) for color in colors
        )
        source.putpalette(
            ImagePalette.ImagePalette(
                "RGB", bytes(component for color in colors for component in color)
            )
        )
        source.save(output, format="PNG", bits=4, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())


@dispatch.register(render)
def _(
    sprite: ItemSprite,
    pokeemerald: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    aliases = {
        "auroraticket": "AURORA_TICKET",
        "dowsing-machine": "ITEMFINDER",
        "mysticticket": "MYSTIC_TICKET",
        "parcel": "DEVON_GOODS",
        "rm-1-key": "ROOM_1_KEY",
        "rm-2-key": "ROOM_2_KEY",
        "rm-4-key": "ROOM_4_KEY",
        "rm-6-key": "ROOM_6_KEY",
        "x-defense": "X_DEFEND",
        "x-sp-atk": "X_SPECIAL",
    }
    stem = sprite.asset.slug.replace("-", "_")
    item_id = aliases.get(sprite.asset.slug, stem.upper())
    icon_path, palette_path = _item_icon_paths(pokeemerald)[item_id]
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
