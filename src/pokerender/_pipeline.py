"""Sequential execution of sprite tasks."""

from collections.abc import Iterable
from pathlib import Path

from rich.progress import Progress

from . import gen1, gen2, gen3
from ._planning import SpriteTask
from ._rendering import RenderedSprite, Rgb555ConversionMethod
from ._sources import SourceSpec, resolve_source


def _source_specs() -> dict[str, SourceSpec]:
    """Return the source repositories used by the renderer invocations."""
    return {
        "pokered": SourceSpec(
            name="pokered",
            repository="pret/pokered",
            commit="a1a22aaf84d1675bcdbaeb194592379d586d838e",
            sha256="be0520c19c43ef2396e6e91ae7bdb46fd7e7b5ea3a76a5f285e2231c0f32ce3c",
        ),
        "pokeyellow": SourceSpec(
            name="pokeyellow",
            repository="pret/pokeyellow",
            commit="e89ead154b9968aa50eed9328ff2b38b6c194382",
            sha256="2abfabd0f83420ce5d3f04d120729d2b3c4f5960ac23a89f1c66fd95477842ff",
        ),
        "pokegold": SourceSpec(
            name="pokegold",
            repository="pret/pokegold",
            commit="656583c939d30f920a316177311a502dd222b57c",
            sha256="dbed7124580157069b0b8c46756573beefffd61d1a5493759040900c17e7ba32",
        ),
        "pokecrystal": SourceSpec(
            name="pokecrystal",
            repository="pret/pokecrystal",
            commit="7a7881d0d62e0ddbd82dcf10e7116807487ac651",
            sha256="e5fee6761305e73e10742482fc2a97a9c2162ce132d821babef72f5dd40a4798",
        ),
        "pokeruby": SourceSpec(
            name="pokeruby",
            repository="pret/pokeruby",
            commit="63a8cbf0016b351a4e68f7036fa0b77e23d2f2c1",
            sha256="fb2bb0fd2947da6b045dee833c683067de4d058b0e07d89585c78e843e9506a4",
        ),
        "pokefirered": SourceSpec(
            name="pokefirered",
            repository="pret/pokefirered",
            commit="c75f352304d529f6ba92d4f74b9cf8b5c3810788",
            sha256="72686d411c84e7c847b678ea88c0a0b76a9f4ef615b63b24938dc3cd77f42ecd",
        ),
        "pokeemerald": SourceSpec(
            name="pokeemerald",
            repository="pret/pokeemerald",
            commit="5eff78649e7170a877b961ef0b3da13b81a16038",
            sha256="1a112b43069ce03571cf09dd3c7d368c2eaa05d04acc6275e4426d5fce98fe56",
        ),
    }


def _source_name(task: SpriteTask) -> str:
    """Return the source required by a task."""
    match task.generation, task.version:
        case 1, "red" | "blue":
            return "pokered"
        case 1, "yellow":
            return "pokeyellow"
        case 2, "gold" | "silver":
            return "pokegold"
        case 2, "crystal":
            return "pokecrystal"
        case 3, "emerald":
            return "pokeemerald"
        case 3, "firered-leafgreen":
            return "pokefirered"
        case 3, "ruby-sapphire":
            return "pokeruby"
        case 1 | 2 | 3, _:
            raise ValueError(f"unsupported version: gen{task.generation}/{task.version}")
        case _:
            raise ValueError(f"unsupported generation: {task.generation}")


def _render_one(
    task: SpriteTask,
    sources: dict[str, Path],
    rgb555_conversion_method: Rgb555ConversionMethod,
) -> RenderedSprite:
    """Render exactly one task using its renderer-specific source."""
    match task.generation, task.version:
        case 1, "red":
            result = gen1.red.render(
                task.category,
                task.pokemon,
                pokered=sources["pokered"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 1, "blue":
            result = gen1.blue.render(
                task.category,
                task.pokemon,
                pokered=sources["pokered"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 1, "yellow":
            result = gen1.yellow.render(
                task.category,
                task.pokemon,
                pokeyellow=sources["pokeyellow"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 2, "gold":
            result = gen2.gold.render(
                task.category,
                task.pokemon,
                pokegold=sources["pokegold"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 2, "silver":
            result = gen2.silver.render(
                task.category,
                task.pokemon,
                pokegold=sources["pokegold"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 2, "crystal":
            result = gen2.crystal.render(
                task.category,
                task.pokemon,
                pokecrystal=sources["pokecrystal"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 3, "emerald":
            result = gen3.emerald.render(
                task.category,
                task.pokemon,
                pokeemerald=sources["pokeemerald"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 3, "firered-leafgreen":
            result = gen3.firered_leafgreen.render(
                task.category,
                task.pokemon,
                pokefirered=sources["pokefirered"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 3, "ruby-sapphire":
            result = gen3.ruby_sapphire.render(
                task.category,
                task.pokemon,
                pokeruby=sources["pokeruby"],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case 1 | 2 | 3, _:
            raise ValueError(f"unsupported version: gen{task.generation}/{task.version}")
        case _:
            raise ValueError(f"unsupported generation: {task.generation}")

    return result


def _destination(
    task: SpriteTask,
    output: Path | None,
    strip_components: int,
    output_as_file: bool,
):
    """Return the PNG destination path for a rendered task."""
    if not 0 <= strip_components <= 3:
        raise ValueError(f"strip_components must be between 0 and 3: {strip_components}")

    if output_as_file:
        return (output if output is not None else Path(task.slug)).with_suffix(".png")

    path_parts = task.path.split("/")
    relative_parts = path_parts[strip_components:]
    return (output or Path("sprites")).joinpath(*relative_parts).with_suffix(".png")


def run(
    tasks: Iterable[SpriteTask],
    source_overrides: dict[str, Path] | None = None,
    *,
    progress: Progress,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    output: Path | None = None,
    strip_components: int = 0,
    output_as_file: bool = False,
):
    """Resolve sources before executing tasks sequentially."""
    task_list = list(tasks)
    overrides = source_overrides or {}
    specs = _source_specs()

    sources: dict[str, Path] = {}
    for task in task_list:
        name = _source_name(task)
        if name in sources:
            continue
        override = overrides.get(name)
        if override is not None:
            if not override.is_dir():
                raise ValueError(f"source path is not a directory: {override}")
            sources[name] = override
        else:
            sources[name] = resolve_source(specs[name], progress)

    if not task_list:
        return

    render_task = progress.add_task(
        "Rendering sprites", total=len(task_list), kind="render", status=""
    )

    for task in task_list:
        destination = _destination(task, output, strip_components, output_as_file)
        result = _render_one(task, sources, rgb555_conversion_method)
        destination.parent.mkdir(parents=True, exist_ok=True)
        result.save_to(destination)
        progress.advance(render_task)

    progress.update(render_task, status="[green]OK[/green]")
