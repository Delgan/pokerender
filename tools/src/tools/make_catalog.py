"""Catalog generation utility."""

import click


def make_catalog() -> None:
    """Create a catalog."""
    pass


@click.command(name="make-catalog")
def command() -> None:
    """Create a catalog."""
    make_catalog()
