"""Sequential execution of sprite tasks."""

from collections.abc import Iterable

from . import gen1, gen2, gen3
from ._planning import SpriteTask


def _render_one(task: SpriteTask) -> None:
    """Render exactly one task."""
    match task.generation, task.version:
        case 1, "red":
            gen1.red.render(task.category, task.pokemon)
        case 1, "blue":
            gen1.blue.render(task.category, task.pokemon)
        case 1, "yellow":
            gen1.yellow.render(task.category, task.pokemon)
        case 2, "gold":
            gen2.gold.render(task.category, task.pokemon)
        case 2, "silver":
            gen2.silver.render(task.category, task.pokemon)
        case 2, "crystal":
            gen2.crystal.render(task.category, task.pokemon)
        case 3, "emerald":
            gen3.emerald.render(task.category, task.pokemon)
        case 3, "firered-leafgreen":
            gen3.firered_leafgreen.render(task.category, task.pokemon)
        case 3, "ruby-sapphire":
            gen3.ruby_sapphire.render(task.category, task.pokemon)
        case 1 | 2 | 3, _:
            raise ValueError(f"unsupported version: gen{task.generation}/{task.version}")
        case _:
            raise ValueError(f"unsupported generation: {task.generation}")



def run(tasks: Iterable[SpriteTask]) -> None:
    """Execute tasks sequentially."""
    for task in tasks:
        _render_one(task)
