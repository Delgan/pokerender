"""Shared helpers for sprite renderers."""

from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Any, TypeVar

from .catalog import Pokemon
from .errors import SpriteUnavailableError

R = TypeVar("R")


def require_supported(supports: Callable[[str, Pokemon], bool]):
    """Decorate a renderer with its version-specific availability check."""

    def decorator(render: Callable[..., R]):
        *_, gen, version = render.__module__.split(".")[-2:]
        version = version.replace("_", "-")

        @wraps(render)
        def wrapped(category: str, pokemon: Pokemon, *args: Path, **kwargs: Any) -> R:
            if not supports(category, pokemon):
                raise SpriteUnavailableError(
                    f"sprite unavailable: {gen}/{version}/{category}/{pokemon.slug}"
                )
            return render(category, pokemon, *args, **kwargs)

        return wrapped

    return decorator
