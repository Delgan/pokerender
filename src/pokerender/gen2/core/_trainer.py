"""Shared generation 2 trainer sprite rendering."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from ..._rendering import (
    RenderedSprite,
    Rgb555ConversionMethod,
    rgb555_to_rgb888,
    rgb888_to_rgb555,
    sbit_555,
)
from ...assets import TrainerSprite
from .._palette import encode_dmg_grayscale


def render_trainer(
    sprite: TrainerSprite,
    trainer_dir: Path,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_sgb_colors: bool = False,
) -> RenderedSprite:
    """Render one opaque generation 2 trainer portrait."""
    # Gold/Silver use Cal's trainer picture as the player's front pic.
    source_names = {
        "black-belt": "blackbelt_t",
        "ethan": "cal",
        "cool-trainer-f": "cooltrainer_f",
        "cool-trainer-m": "cooltrainer_m",
        "fisherman": "fisher",
        "lance": "champion",
        "professor-oak": "oak",
        "psychic-m": "psychic_t",
        "rocket-grunt-f": "grunt_f",
        "rocket-grunt-m": "grunt_m",
        "school-kid-m": "schoolboy",
        "silver": "rival1",
        "silver-early": "rival1",
        "silver-late": "rival2",
    }
    source_name = source_names.get(sprite.asset.slug, sprite.asset.slug.replace("-", "_"))
    # Crystal stores Ethan's portrait as Chris and uses Cal's palette for it.
    player_sources = {"ethan": ("chris", "cal"), "kris": ("kris", "falkner")}
    player_source = player_sources.get(sprite.asset.slug)
    player_path = (
        trainer_dir.parent / "player" / f"{player_source[0]}.png"
        if player_source is not None
        else None
    )
    if player_source is not None and player_path is not None and player_path.is_file():
        source_path = player_path
        with Image.open(source_path) as player:
            player.load()
            if player.mode != "L" or player.size != (56, 56):
                raise ValueError(f"expected a 56x56 grayscale player sprite: {source_path}")
            pixels = player.tobytes()
            levels = sorted(set(pixels), reverse=True)
            if len(levels) != 4:
                raise ValueError(f"expected a four-colour player sprite: {source_path}")
            indices = {level: index for index, level in enumerate(levels)}
            source = Image.frombytes("P", player.size, bytes(indices[pixel] for pixel in pixels))
        palette_path = trainer_dir / f"{player_source[1]}.png"
        with Image.open(palette_path) as palette_source:
            raw_palette = palette_source.getpalette()
        if raw_palette is None or len(raw_palette) < 12:
            raise ValueError(f"player trainer palette is missing: {palette_path}")
        source.putpalette(raw_palette)
    else:
        source_path = trainer_dir / f"{source_name}.png"
        source = Image.open(source_path)

    output = BytesIO()
    with source:
        source.load()
        if source.mode != "P" or source.size != (56, 56):
            raise ValueError(f"expected a 56x56 indexed trainer sprite: {source_path}")

        raw_palette = source.getpalette()
        if raw_palette is None or len(raw_palette) < 12 or any(source.histogram()[4:]):
            raise ValueError(f"expected a four-colour indexed trainer sprite: {source_path}")
        colors = tuple(
            rgb555_to_rgb888(
                rgb888_to_rgb555(
                    (raw_palette[index], raw_palette[index + 1], raw_palette[index + 2])
                ),
                rgb555_conversion_method,
            )
            for index in range(0, 12, 3)
        )
        source.putpalette(
            ImagePalette.ImagePalette(
                "RGB", bytes(component for color in colors for component in color)
            )
        )
        source.info.pop("transparency", None)
        if no_sgb_colors:
            return RenderedSprite(encode_dmg_grayscale(source))
        source.save(output, format="PNG", bits=2, pnginfo=sbit_555(), compress_level=9)

    return RenderedSprite(output.getvalue())
