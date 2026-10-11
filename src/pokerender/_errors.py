"""Exceptions raised by pokerender."""


class SpriteUnavailableError(ValueError):
    """The requested sprite is not present in the selected game version."""


class SourceResolutionError(RuntimeError):
    """A source repository could not be downloaded or resolved."""

    def __init__(self, repository: str, detail: str) -> None:
        self.repository = repository
        self.detail = detail
        super().__init__(f"{repository}: {detail}")
