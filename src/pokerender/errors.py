"""Exceptions raised by pokerender."""


class SpriteUnavailableError(ValueError):
    """The requested sprite is not present in the selected game version."""
