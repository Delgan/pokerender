"""Helpers for loading resources packaged with pokerender."""

from importlib.resources import files
from importlib.resources.abc import Traversable


def get_packaged_data() -> Traversable:
    """Return the packaged ``_data`` directory."""
    return files("pokerender") / "_data"
