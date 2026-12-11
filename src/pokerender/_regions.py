"""Regional variants of the game data used by the renderers."""

from enum import Enum, auto


class Region(Enum):
    """Identifiers for the regional data variants."""

    INTERNATIONAL = auto()
    JAPANESE = auto()
