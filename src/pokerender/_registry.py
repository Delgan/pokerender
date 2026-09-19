"""Registry of renderer implementations."""

from dataclasses import dataclass
from typing import Protocol

from . import gen1, gen2, gen3
from .catalog import Pokemon


class Renderer(Protocol):
    """Interface implemented by each game-version renderer module."""

    def categories(self) -> tuple[str, ...]:
        """Return the sprite categories provided by the renderer."""
        ...

    def supports(self, category: str, pokemon: Pokemon) -> bool:
        """Return whether the renderer provides a requested sprite."""
        ...


@dataclass(frozen=True, slots=True)
class RendererSpec:
    """Metadata for a generation/version renderer."""

    generation: int
    version: str
    renderer: Renderer


def renderer_specs() -> list[RendererSpec]:
    """Return the renderer specifications known to the application."""
    return [
        RendererSpec(1, "red", gen1.red),
        RendererSpec(1, "blue", gen1.blue),
        RendererSpec(1, "yellow", gen1.yellow),
        RendererSpec(2, "gold", gen2.gold),
        RendererSpec(2, "silver", gen2.silver),
        RendererSpec(2, "crystal", gen2.crystal),
        RendererSpec(3, "firered-leafgreen", gen3.firered_leafgreen),
        RendererSpec(3, "ruby-sapphire", gen3.ruby_sapphire),
        RendererSpec(3, "emerald", gen3.emerald),
    ]


def renderer_spec(generation: int, name: str) -> RendererSpec:
    """Return the renderer specification for a generation and version."""
    specs = renderer_specs()
    for spec in specs:
        if spec.generation == generation and spec.version == name:
            return spec
    if any(spec.generation == generation for spec in specs):
        raise ValueError(f"unsupported version: gen{generation}/{name}")
    raise ValueError(f"unsupported generation: {generation}")
