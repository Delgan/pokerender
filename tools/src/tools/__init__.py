"""Command-line utilities for pokerender."""

import click

from .compare_images import command as compare_images_command
from .download_bulbapedia_sprites import command as download_bulbapedia_sprites_command
from .make_json_catalog import command as make_json_catalog_command
from .make_transparency_mask import command as make_transparency_mask_command
from .png_to_gif import command as png_to_gif_command
from .pnginfo import command as pnginfo_command
from .restructure_for_pokeapi import command as restructure_for_pokeapi_command


@click.group()
def main() -> None:
    """Run pokerender utilities."""


main.add_command(compare_images_command)
main.add_command(pnginfo_command)
main.add_command(png_to_gif_command)
main.add_command(download_bulbapedia_sprites_command)
main.add_command(make_json_catalog_command)
main.add_command(make_transparency_mask_command)
main.add_command(restructure_for_pokeapi_command)
