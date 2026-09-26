"""Generation 2 Silver renderer."""

from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from .._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    require_supported,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
)
from ..catalog import Pokemon
from ._palette import read_rgb555_palette


def _palette(
    source: Image.Image,
    shiny: bool,
    palette_source: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> ImagePalette.ImagePalette:
    if shiny:
        middle = tuple(
            rgb555_to_rgb888(color, rgb555_conversion_method)
            for color in read_rgb555_palette(palette_source)
        )
        colors = ((255, 255, 255), middle[0], middle[1], (0, 0, 0))
    else:
        raw = source.getpalette()
        if raw is None or len(raw) < 12:
            raise ValueError("expected a four-colour indexed Pokémon sprite")
        colors = tuple(
            rgb555_to_rgb888(
                rgb888_to_rgb555((raw[index], raw[index + 1], raw[index + 2])),
                rgb555_conversion_method,
            )
            for index in range(0, 12, 3)
        )

    # Index 4 is used for the transparent canvas background.
    return ImagePalette.ImagePalette(
        "RGB", bytes(component for color in (*colors, (255, 255, 255)) for component in color)
    )


def categories() -> tuple[str, ...]:
    """Return the categories supported by Silver."""
    return ("front-regular", "back-regular", "front-shiny", "back-shiny")


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Silver contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


@require_supported(supports)
def render(
    category: str,
    pokemon: Pokemon,
    pokegold: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one Silver sprite."""
    species = {
        "farfetchd": "farfetch_d",
        "mr-mime": "mr__mime",
    }.get(pokemon.species, pokemon.species.replace("-", "_"))
    if pokemon.species == "unown":
        # The unown entry without a variant is the A form in the source data.
        species = f"unown_{pokemon.variant or 'a'}"

    source_dir = pokegold / "gfx" / "pokemon" / species
    is_back = category.startswith("back-")
    shiny = category.endswith("-shiny")

    offset = (8, 8)
    if is_back:
        source_path = source_dir / "back.png"
    else:
        source_path = source_dir / "front_silver.png"
        if not source_path.exists():
            source_path = source_dir / "front.png"
        offset = (0, 0)

    palette_path = source_dir / "shiny.pal"
    if pokemon.species == "unown":
        palette_path = source_dir.parent / "unown" / "shiny.pal"
    mask_name = pokemon.slug
    mask_category = "back" if is_back else "front"
    mask_path = files("pokerender").joinpath(
        "data", "gen2-transparency-masks", "silver", mask_category, f"{mask_name}.png"
    )

    with Image.open(source_path) as source, mask_path.open("rb") as mask_file:
        source.load()
        if not is_back:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(source.width)
            if offset is None or source.width != source.height:
                raise ValueError(f"unsupported front sprite dimensions: {source_path}")

        mask = Image.open(mask_file)
        mask.load()
        if mask.size != source.size:
            raise ValueError(
                f"expected a {source.width}x{source.height} transparency mask: {mask_path}"
            )

        palette = _palette(source, shiny, palette_path, rgb555_conversion_method)
        canvas = Image.new("P", (56, 56), 4)
        canvas.putpalette(palette)
        canvas.paste(source, offset)
        canvas.paste(
            4,
            (offset[0], offset[1], offset[0] + source.width, offset[1] + source.height),
            mask,
        )
        canvas.info["transparency"] = 4

        output = BytesIO()
        # Let Pillow choose the minimum bit depth for the five palette entries.
        canvas.save(output, format="PNG", compress_level=9)

    return RenderedSprite(output.getvalue())
