"""Generation 3 Emerald renderer."""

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
    pokemon_set = PokemonSet(gen=3, exclude=("deoxys-defense", "deoxys-attack"))
    trainer_set = TrainerSet(
        gen=3,
        exclude=(
            "bill",
            "blue",
            "cool-couple",
            "crush-girl",
            "crush-kin",
            "daisy",
            "magma-admin-f",
            "mr-fuji",
            "painter",
        ),
    )
    item_set = ItemSet(gen=3)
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
    trainer_source_names = {
        "anabel": "salon_maiden_anabel",
        "archie": "aqua_leader_archie",
        "brandon": "pyramid_king_brandon",
        "brawly": "leader_brawly",
        "drake": "elite_four_drake",
        "flannery": "leader_flannery",
        "greta": "arena_tycoon_greta",
        "glacia": "elite_four_glacia",
        "juan": "leader_juan",
        "lucy": "pike_queen_lucy",
        "maxie": "magma_leader_maxie",
        "noland": "factory_head_noland",
        "norman": "leader_norman",
        "phoebe": "elite_four_phoebe",
        "roxanne": "leader_roxanne",
        "spenser": "palace_maven_spenser",
        "sidney": "elite_four_sidney",
        "tate-and-liza": "leader_tate_and_liza",
        "tucker": "dome_ace_tucker",
        "wallace": "champion_wallace",
        "wattson": "leader_wattson",
        "winona": "leader_winona",
    }
    sprite_name = trainer_source_names.get(
        sprite.asset.slug,
        sprite.asset.slug.replace("cool-trainer-", "cooltrainer-").replace("-", "_"),
    )
    if sprite_name == "magma_admin_m":
        sprite_name = "magma_admin"
    if sprite.asset.slug == "professor-birch":
        source_path = pokeemerald / "graphics" / "birch_speech" / "birch.png"
    else:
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
    icon_path, palette_path = item_icon_paths(pokeemerald, item_id)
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
