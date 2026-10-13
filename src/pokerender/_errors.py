"""Exceptions raised by pokerender."""


class SpriteUnavailableError(ValueError):
    """The requested sprite is not present in the selected game version."""


class SourceResolutionError(RuntimeError):
    """A game source could not be resolved."""

    def __init__(self, source: str, detail: str) -> None:
        self.source = source
        self.detail = detail
        super().__init__(f"{source}: {detail}")
