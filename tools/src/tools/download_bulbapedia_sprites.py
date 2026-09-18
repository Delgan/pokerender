"""Bulbapedia sprite downloader utility."""

import click


def download_bulbapedia_sprites() -> None:
    """Download sprites from Bulbapedia."""
    pass


@click.command(name="download-bulbapedia-sprites")
def command() -> None:
    """Download sprites from Bulbapedia."""
    download_bulbapedia_sprites()
