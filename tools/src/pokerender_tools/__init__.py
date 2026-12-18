"""Command-line utilities for pokerender."""

import click

from .compare_images import command as compare_images_command
from .generate_for_pokeapi import command as generate_for_pokeapi_command
from .make_flythrough_animation import command as make_flythrough_animation_command
from .make_json_catalog import command as make_json_catalog_command
from .make_transparency_mask import command as make_transparency_mask_command
from .png_info import command as png_info_command
from .png_to_gif import command as png_to_gif_command
from .show_indexed_image import command as show_indexed_image_command


@click.group()
def main() -> None:
    """Run pokerender utilities."""


main.add_command(compare_images_command)
main.add_command(png_info_command)
main.add_command(png_to_gif_command)
main.add_command(make_json_catalog_command)
main.add_command(make_transparency_mask_command)
main.add_command(make_flythrough_animation_command)
main.add_command(generate_for_pokeapi_command)
main.add_command(show_indexed_image_command)
