"""Transparency mask generation utility."""

from pathlib import Path

import click
from PIL import Image


def make_transparency_mask(source: Path, destination: Path) -> None:
    """Save a 1-bit mask for the transparent pixels in *source*.

    Background pixels (alpha 255) are written as 0 and transparent pixels
    (alpha 0) are written as 1. Semi-transparent pixels are rejected.
    """
    with Image.open(source) as image:
        has_alpha = "A" in image.getbands() or "transparency" in image.info
        if not has_alpha:
            raise ValueError("input image does not contain a transparency channel")

        alpha = image.convert("RGBA").getchannel("A")
        alpha_values = alpha.getcolors(maxcolors=256) or []
        invalid_values = {
            value
            for _, value in alpha_values
            if value not in (0, 255)
        }
        if invalid_values:
            values = ", ".join(str(value) for value in sorted(invalid_values))
            raise ValueError(
                "input image contains semi-transparent pixels "
                f"(alpha values: {values})"
            )

        mask = alpha.point(lambda value: 255 if value == 0 else 0).convert("1")
        mask.save(destination, format="PNG")


@click.command(name="make-transparency-mask")
@click.argument(
    "source",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.argument(
    "destination",
    type=click.Path(dir_okay=False, path_type=Path),
)
def command(source: Path, destination: Path) -> None:
    """Create a 1-bit transparency mask from an image."""
    try:
        make_transparency_mask(source, destination)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
